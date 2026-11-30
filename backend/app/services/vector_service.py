import logging
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.errors import storage_unavailable
from app.services.chunk_service import Chunk

logger = logging.getLogger(__name__)
COLLECTION_NAME = "documind_minilm_chunks_v1"


@dataclass(frozen=True, slots=True)
class Match:
    chunk: Chunk
    distance: float


@contextmanager
def _chroma_operation() -> Iterator[None]:
    try:
        yield
    except Exception as exc:
        logger.warning("Vector store operation failed (%s)", type(exc).__name__)
        raise storage_unavailable() from exc


class VectorStore:
    def __init__(self, directory: Path):
        with _chroma_operation():
            self._client = chromadb.PersistentClient(
                path=str(directory), settings=ChromaSettings(anonymized_telemetry=False)
            )
            try:
                self._collection = self._client.get_or_create_collection(
                    name=COLLECTION_NAME,
                    embedding_function=None,
                    configuration={"hnsw": {"space": "cosine"}},
                )
                self._batch_size = min(256, self._client.get_max_batch_size())
            except Exception:
                self._client.close()
                raise

    def close(self) -> None:
        self._client.close()

    def count(self) -> int:
        with _chroma_operation():
            return self._collection.count()

    def add(self, chunks: list[Chunk], embeddings: list[list[float]]) -> None:
        with _chroma_operation():
            for start in range(0, len(chunks), self._batch_size):
                end = start + self._batch_size
                batch = chunks[start:end]
                self._collection.upsert(
                    ids=[chunk.chunk_id for chunk in batch],
                    documents=[chunk.text for chunk in batch],
                    embeddings=embeddings[start:end],
                    metadatas=[
                        {
                            "chunk_id": chunk.chunk_id,
                            "document_id": chunk.document_id,
                            "document_name": chunk.document_name,
                            "page_number": chunk.page_number,
                        }
                        for chunk in batch
                    ],
                )

    def search(self, embedding: list[float], document_ids: list[str], limit: int) -> list[Match]:
        if not document_ids:
            return []
        with _chroma_operation():
            results = self._collection.query(
                query_embeddings=[embedding],
                n_results=limit,
                where={"document_id": {"$in": document_ids}},
                include=["documents", "metadatas", "distances"],
            )
            return [
                Match(
                    Chunk(
                        chunk_id=chunk_id,
                        document_id=str(metadata["document_id"]),
                        document_name=str(metadata["document_name"]),
                        page_number=int(metadata["page_number"]),
                        text=text,
                    ),
                    distance,
                )
                for chunk_id, text, metadata, distance in zip(
                    results["ids"][0],
                    results["documents"][0],
                    results["metadatas"][0],
                    results["distances"][0],
                    strict=True,
                )
            ]

    def delete(self, document_id: str) -> None:
        with _chroma_operation():
            self._collection.delete(where={"document_id": document_id})
