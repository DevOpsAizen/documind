from typing import Annotated

from fastapi import APIRouter, File, Response, UploadFile
from fastapi.responses import FileResponse

from app.api.dependencies import DocumentId, Documents
from app.errors import AppError
from app.schemas import UploadedDocument, UploadIssue, UploadResponse
from app.services.pdf_service import display_filename

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post(
    "/upload",
    status_code=201,
    responses={
        207: {"model": UploadResponse, "description": "Mixed upload results"},
        409: {"model": UploadResponse, "description": "Duplicate PDF"},
        415: {"model": UploadResponse, "description": "Not a PDF"},
    },
)
def upload_documents(
    files: Annotated[list[UploadFile], File(description="One or more PDF files")],
    response: Response,
    workspace: Documents,
) -> UploadResponse:
    max_files = workspace.settings.max_files_per_upload
    if len(files) > max_files:
        raise AppError(413, "too_many_files", f"Upload up to {max_files} PDFs at a time.")

    result = UploadResponse(documents=[], errors=[])
    for file in files:
        try:
            try:
                data = file.file.read(workspace.settings.max_upload_bytes + 1)
            except OSError as exc:
                raise AppError(503, "upload_read_failed", "The upload couldn't be read.") from exc
            result.documents.append(workspace.upload(file.filename, data))
        except AppError as exc:
            result.errors.append(
                UploadIssue(
                    filename=display_filename(file.filename) or "Unnamed file",
                    code=exc.code,
                    detail=exc.detail,
                    status=exc.status,
                )
            )
    if result.errors:
        statuses = {error.status for error in result.errors}
        response.status_code = 207
        if not result.documents and len(statuses) == 1:
            response.status_code = statuses.pop()
    return result


@router.get("")
def list_documents(workspace: Documents) -> list[UploadedDocument]:
    return workspace.catalog.list_ready()


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: DocumentId, workspace: Documents) -> Response:
    workspace.delete(document_id)
    return Response(status_code=204)


@router.get(
    "/{document_id}/file",
    response_class=FileResponse,
    responses={200: {"content": {"application/pdf": {}}}},
)
def preview_document(document_id: DocumentId, workspace: Documents) -> FileResponse:
    document, path = workspace.file(document_id)
    return FileResponse(
        path,
        filename=document.name,
        media_type="application/pdf",
        content_disposition_type="inline",
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"},
    )
