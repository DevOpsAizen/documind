from contextlib import closing

import pymupdf as fitz
import pytest

from app.config import Settings
from app.services.document_service import DocumentService
from app.services.embedding_service import EmbeddingService


@pytest.fixture
def workspace_settings(tmp_path):
    return Settings(
        _env_file=None,
        groq_api_key="",
        chroma_persist_directory=tmp_path / "chroma",
        document_db_path=tmp_path / "documents.sqlite3",
        upload_directory=tmp_path / "uploads",
        max_upload_mb=1,
    )


@pytest.fixture
def encoder():
    class FakeEncoder:
        def __init__(self):
            self.calls = []

        def encode(self, texts, **kwargs):
            self.calls.append(texts)
            return [
                [1, 0, 0]
                if "turbine" in text.lower()
                else [0, 1, 0]
                if "coffee" in text.lower()
                else [0, 0, 1]
                for text in texts
            ]

    return FakeEncoder()


@pytest.fixture
def embeddings(encoder):
    return EmbeddingService(lambda: encoder)


@pytest.fixture
def document_store(workspace_settings, embeddings):
    with closing(DocumentService(workspace_settings, embeddings)) as store:
        yield store


@pytest.fixture
def make_pdf():
    def create(*pages: str, password: str | None = None) -> bytes:
        with fitz.open() as document:
            for text in pages:
                page = document.new_page()
                if text:
                    page.insert_textbox(fitz.Rect(60, 60, 535, 780), text, fontsize=11)
            if password:
                return document.tobytes(
                    encryption=fitz.PDF_ENCRYPT_AES_256,
                    owner_pw="owner-example",
                    user_pw=password,
                )
            return document.tobytes()

    return create
