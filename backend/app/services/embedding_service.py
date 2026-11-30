import logging
from collections.abc import Callable, Iterable
from math import isfinite
from threading import Lock
from typing import Protocol

from app.errors import AppError
from app.schemas import EmbeddingStatus

logger = logging.getLogger(__name__)
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class SentenceEncoder(Protocol):
    def encode(
        self,
        texts: list[str],
        *,
        batch_size: int,
        normalize_embeddings: bool,
        show_progress_bar: bool,
    ) -> Iterable[Iterable[float]]: ...


def load_minilm() -> SentenceEncoder:
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(
        MODEL_NAME, device="cpu", trust_remote_code=False, model_kwargs={"use_safetensors": True}
    )


class EmbeddingService:
    def __init__(self, load_model: Callable[[], SentenceEncoder] = load_minilm):
        self._load_model = load_model
        self._model: SentenceEncoder | None = None
        self._lock = Lock()
        self.status: EmbeddingStatus = "idle"

    def encode(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        unique_texts = list(dict.fromkeys(texts))
        with self._lock:
            try:
                if self._model is None:
                    self.status = "loading"
                    self._model = self._load_model()
                vectors = [
                    list(map(float, vector))
                    for vector in self._model.encode(
                        unique_texts,
                        batch_size=32,
                        normalize_embeddings=True,
                        show_progress_bar=False,
                    )
                ]
                if len(vectors) != len(unique_texts) or not all(
                    vector and len(vector) == len(vectors[0]) and all(map(isfinite, vector))
                    for vector in vectors
                ):
                    raise ValueError("Invalid embedding shape or values")
            except Exception as exc:
                self.status = "unavailable"
                logger.warning("Embedding generation failed (%s)", type(exc).__name__)
                raise AppError(
                    503,
                    "embedding_unavailable",
                    "The embedding model couldn't process this request. Try again shortly.",
                ) from exc
            self.status = "ready"

        by_text = dict(zip(unique_texts, vectors, strict=True))
        return [by_text[text] for text in texts]
