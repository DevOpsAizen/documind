from typing import Annotated

from fastapi import Depends, Path, Request

from app.errors import storage_unavailable
from app.services.document_service import DocumentService
from app.services.rag_service import RagService


def get_documents(request: Request) -> DocumentService:
    documents = request.app.state.documents
    if documents is None:
        raise storage_unavailable()
    return documents


def get_rag(request: Request) -> RagService:
    rag = request.app.state.rag
    if rag is None:
        raise storage_unavailable()
    return rag


Documents = Annotated[DocumentService, Depends(get_documents)]
Rag = Annotated[RagService, Depends(get_rag)]
DocumentId = Annotated[str, Path(pattern=r"^[0-9a-f]{64}$")]
