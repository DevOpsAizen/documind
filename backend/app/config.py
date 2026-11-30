from pathlib import Path
from typing import Self

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    groq_api_key: SecretStr = SecretStr("")
    groq_model: str = Field(default="openai/gpt-oss-20b", min_length=1)
    chroma_persist_directory: Path = Path("storage/chroma")
    upload_directory: Path = Path("uploads")
    document_db_path: Path = Path("storage/documents.sqlite3")
    max_upload_mb: int = Field(default=20, ge=1, le=100)
    max_files_per_upload: int = Field(default=8, ge=1, le=20)
    max_pdf_pages: int = Field(default=500, ge=1)
    max_pdf_text_chars: int = Field(default=2_000_000, ge=1)
    chunk_size: int = Field(default=800, ge=100, le=4000)
    chunk_overlap: int = Field(default=150, ge=0)
    retrieval_top_k: int = Field(default=5, ge=1, le=10)
    max_cosine_distance: float = Field(default=0.78, gt=0, le=2)
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            f"http://{host}:{port}" for host in ("localhost", "127.0.0.1") for port in (5173, 4173)
        ]
    )

    @field_validator("chroma_persist_directory", "upload_directory", "document_db_path")
    @classmethod
    def resolve_data_path(cls, value: Path) -> Path:
        return (BACKEND_DIR / value).resolve()

    @model_validator(mode="after")
    def validate_chunking(self) -> Self:
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE.")
        return self

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def groq_configured(self) -> bool:
        return self.groq_api_key.get_secret_value().strip() not in {"", "your_groq_api_key"}
