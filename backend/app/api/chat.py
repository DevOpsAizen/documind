from fastapi import APIRouter

from app.api.dependencies import Rag
from app.schemas import ChatRequest, ChatResponse

router = APIRouter(tags=["Chat"])


@router.post("/chat")
def chat(payload: ChatRequest, rag: Rag) -> ChatResponse:
    return rag.answer(payload.question)
