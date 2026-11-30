from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EmbeddingStatus = Literal["idle", "loading", "ready", "unavailable"]
GroqStatus = Literal["not_configured", "configured", "reachable", "unavailable"]


class UploadedDocument(BaseModel):
    id: str
    name: str
    page_count: int
    chunk_count: int
    size_bytes: int
    uploaded_at: datetime


class ChatRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    question: str = Field(min_length=1, max_length=2000)


class Citation(BaseModel):
    document_id: str
    document_name: str
    page_number: int
    chunk_id: str
    snippet: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[Citation]


class ErrorResponse(BaseModel):
    code: str
    detail: str


class UploadIssue(ErrorResponse):
    filename: str
    status: int


class UploadResponse(BaseModel):
    documents: list[UploadedDocument]
    errors: list[UploadIssue]


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    storage: Literal["ready", "unavailable"]
    embeddings: EmbeddingStatus
    groq: GroqStatus
    model: str | None
    max_upload_bytes: int
    max_files_per_upload: int
