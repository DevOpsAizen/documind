from fastapi import APIRouter, Request

from app.errors import AppError
from app.schemas import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health")
def health(request: Request, probe: bool = False) -> HealthResponse:
    state = request.app.state
    storage_ready = state.documents is not None
    if storage_ready:
        try:
            state.documents.catalog.ids(ready=True)
            state.documents.vectors.count()
        except AppError:
            storage_ready = False

    groq = state.groq.status(probe=probe)
    ready = (
        storage_ready
        and state.embeddings.status != "unavailable"
        and groq in {"configured", "reachable"}
    )
    return HealthResponse(
        status="ok" if ready else "degraded",
        storage="ready" if storage_ready else "unavailable",
        embeddings=state.embeddings.status,
        groq=groq,
        model=state.settings.groq_model if groq != "not_configured" else None,
        max_upload_bytes=state.settings.max_upload_bytes,
        max_files_per_upload=state.settings.max_files_per_upload,
    )
