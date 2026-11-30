import logging
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from threading import Lock

from app.config import Settings
from app.errors import AppError, storage_unavailable
from app.schemas import UploadedDocument
from app.services.chunk_service import Chunker
from app.services.document_catalog import DocumentCatalog
from app.services.embedding_service import EmbeddingService
from app.services.pdf_service import display_filename, extract_pdf
from app.services.vector_service import VectorStore

logger = logging.getLogger(__name__)


class DocumentService:
    def __init__(self, settings: Settings, embeddings: EmbeddingService):
        self.settings = settings
        self.embeddings = embeddings
        self.chunker = Chunker(settings.chunk_size, settings.chunk_overlap)
        self._mutations = Lock()
        try:
            settings.upload_directory.mkdir(parents=True, exist_ok=True)
            settings.document_db_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise storage_unavailable() from exc
        self.catalog = DocumentCatalog(settings.document_db_path)
        pending = self.catalog.ids(ready=False)
        self.vectors = VectorStore(settings.chroma_persist_directory)
        for document_id in pending:
            self._try_purge(document_id)

    def close(self) -> None:
        self.vectors.close()

    def _path(self, document_id: str) -> Path:
        return self.settings.upload_directory / f"{document_id}.pdf"

    def upload(self, filename: str | None, data: bytes) -> UploadedDocument:
        if len(data) > self.settings.max_upload_bytes:
            raise AppError(
                413, "file_too_large", f"PDFs must be {self.settings.max_upload_mb} MB or less."
            )

        name = display_filename(filename)
        document_id = sha256(data).hexdigest()
        with self._mutations:
            existing = self.catalog.get(document_id)
            if existing and existing[1]:
                raise AppError(409, "duplicate_document", "This PDF is already in your workspace.")
            if existing:
                self._purge(document_id)

            pdf = extract_pdf(
                data,
                name,
                max_pages=self.settings.max_pdf_pages,
                max_text_chars=self.settings.max_pdf_text_chars,
            )
            chunks = self.chunker.split(pdf, document_id, name)
            embeddings = self.embeddings.encode([chunk.text for chunk in chunks])
            document = UploadedDocument(
                id=document_id,
                name=name,
                page_count=pdf.page_count,
                chunk_count=len(chunks),
                size_bytes=len(data),
                uploaded_at=datetime.now(UTC),
            )

            # Staged records let startup recover writes interrupted before publication.
            self.catalog.stage(document)
            try:
                self._path(document_id).write_bytes(data)
                self.vectors.add(chunks, embeddings)
                self.catalog.set_ready(document_id, True)
            except (AppError, OSError) as exc:
                self._try_purge(document_id)
                if isinstance(exc, AppError):
                    raise
                raise storage_unavailable() from exc
            return document

    def delete(self, document_id: str) -> None:
        with self._mutations:
            if self.catalog.get(document_id) is None:
                raise AppError(404, "document_not_found", "This document isn't in your workspace.")
            self.catalog.set_ready(document_id, False)
            self._purge(document_id)

    def file(self, document_id: str) -> tuple[UploadedDocument, Path]:
        existing = self.catalog.get(document_id)
        path = self._path(document_id)
        if existing is None or not existing[1] or not path.is_file():
            raise AppError(404, "document_not_found", "This document isn't in your workspace.")
        return existing[0], path

    def _purge(self, document_id: str) -> None:
        self.vectors.delete(document_id)
        try:
            self._path(document_id).unlink(missing_ok=True)
        except OSError as exc:
            raise storage_unavailable() from exc
        self.catalog.remove(document_id)

    def _try_purge(self, document_id: str) -> None:
        try:
            self._purge(document_id)
        except AppError:
            logger.warning("Deferred cleanup of document %s", document_id)
