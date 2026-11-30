import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.api import chat, documents, health
from app.api.upload_limit import UploadBodyLimit, combined_size_error
from app.config import Settings
from app.errors import AppError
from app.schemas import ErrorResponse
from app.services.document_service import DocumentService
from app.services.embedding_service import EmbeddingService
from app.services.groq_service import GroqService
from app.services.rag_service import RagService

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    *,
    embeddings: EmbeddingService | None = None,
    groq_service: GroqService | None = None,
) -> FastAPI:
    settings = settings if settings is not None else Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        state = app.state
        state.settings = settings
        state.embeddings = embeddings if embeddings is not None else EmbeddingService()
        state.groq = groq_service if groq_service is not None else GroqService(settings)
        state.documents = None
        state.rag = None
        try:
            state.documents = DocumentService(settings, state.embeddings)
            state.rag = RagService(state.documents, state.groq)
        except AppError:
            logger.error("Document storage could not be opened. Check the backend storage paths.")
        try:
            yield
        finally:
            if state.documents is not None:
                state.documents.close()

    app = FastAPI(title="DocuMind", version="1.0.0", lifespan=lifespan)
    app.add_middleware(
        UploadBodyLimit, max_bytes=settings.max_files_per_upload * settings.max_upload_bytes + 65536
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @app.exception_handler(AppError)
    async def app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status,
            content=ErrorResponse(code=exc.code, detail=exc.detail).model_dump(),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, _exc: RequestValidationError) -> JSONResponse:
        messages = {
            "/api/chat": "Enter a question between 1 and 2,000 characters.",
            "/api/documents/upload": "Attach one or more PDF files in the 'files' field.",
        }
        detail = messages.get(request.url.path.rstrip("/"), "The request has invalid values.")
        return JSONResponse(status_code=422, content={"code": "invalid_request", "detail": detail})

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        if getattr(request.state, "upload_limit_exceeded", False):
            return combined_size_error()
        detail = str(exc.detail)
        if exc.status_code == 400 and request.url.path.rstrip("/") == "/api/documents/upload":
            detail = "The PDF upload could not be read. Check the files and retry."
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": "http_error", "detail": detail},
            headers=exc.headers,
        )

    @app.exception_handler(Exception)
    async def unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.error("Unexpected API error (%s)", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={"code": "internal_error", "detail": "Something went wrong. Please retry."},
        )

    for router in (documents.router, chat.router, health.router):
        app.include_router(router, prefix="/api")
    return app


app = create_app()
