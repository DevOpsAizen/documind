import logging
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path

from app.errors import storage_unavailable
from app.schemas import UploadedDocument

logger = logging.getLogger(__name__)


class DocumentCatalog:
    def __init__(self, path: Path):
        self.path = path
        with self._connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    page_count INTEGER NOT NULL,
                    chunk_count INTEGER NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    uploaded_at TEXT NOT NULL,
                    ready INTEGER NOT NULL DEFAULT 0
                )
            """)

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        try:
            with closing(sqlite3.connect(self.path)) as conn, conn:
                conn.row_factory = sqlite3.Row
                yield conn
        except sqlite3.Error as exc:
            logger.warning("Document catalog operation failed (%s)", type(exc).__name__)
            raise storage_unavailable() from exc

    def list_ready(self) -> list[UploadedDocument]:
        with self._connection() as conn:
            return [
                UploadedDocument.model_validate(dict(row))
                for row in conn.execute(
                    "SELECT * FROM documents WHERE ready = 1 ORDER BY uploaded_at DESC, id"
                )
            ]

    def get(self, document_id: str) -> tuple[UploadedDocument, bool] | None:
        with self._connection() as conn:
            row = conn.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
        return (UploadedDocument.model_validate(dict(row)), bool(row["ready"])) if row else None

    def ids(self, *, ready: bool) -> list[str]:
        with self._connection() as conn:
            rows = conn.execute("SELECT id FROM documents WHERE ready = ?", (ready,))
            return [row["id"] for row in rows]

    def stage(self, document: UploadedDocument) -> None:
        with self._connection() as conn:
            conn.execute(
                """INSERT INTO documents
                    (id, name, page_count, chunk_count, size_bytes, uploaded_at)
                VALUES (:id, :name, :page_count, :chunk_count, :size_bytes, :uploaded_at)""",
                document.model_dump(mode="json"),
            )

    def set_ready(self, document_id: str, ready: bool) -> None:
        with self._connection() as conn:
            conn.execute("UPDATE documents SET ready = ? WHERE id = ?", (ready, document_id))

    def remove(self, document_id: str) -> None:
        with self._connection() as conn:
            conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))
