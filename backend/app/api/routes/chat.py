import logging

from fastapi import APIRouter, HTTPException, status
from langchain_core.messages import AIMessage, HumanMessage

from app.api.deps import SessionStoreDep
from app.core.exceptions import LLMConfigurationError, SessionNotFoundError
from app.schemas.chat import (
    ChatHistoryMessage,
    ChatHistoryResponse,
    ChatRequest,
    ChatResponse,
    SourceChunk,
)
from app.services.rag_service import generate_answer

logger = logging.getLogger(__name__)
router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, session_store: SessionStoreDep) -> ChatResponse:
    try:
        session = session_store.get(payload.session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message) from exc

    try:
        answer, source_docs = generate_answer(
            vector_store=session.vector_store,
            chat_history=session.chat_history,
            user_input=payload.message,
        )
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=exc.message) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception("Chat generation failed for session=%s", payload.session_id)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to generate a response: {exc}",
        ) from exc

    session.chat_history.append(HumanMessage(content=payload.message))
    session.chat_history.append(AIMessage(content=answer))

    sources = [
        SourceChunk(content=doc.page_content[:500], source=doc.metadata.get("source"))
        for doc in source_docs
    ]
    return ChatResponse(session_id=payload.session_id, answer=answer, sources=sources)


@router.get("/chat/{session_id}/history", response_model=ChatHistoryResponse)
def get_history(session_id: str, session_store: SessionStoreDep) -> ChatHistoryResponse:
    try:
        session = session_store.get(session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message) from exc

    messages = [
        ChatHistoryMessage(role="ai" if isinstance(m, AIMessage) else "human", content=m.content)
        for m in session.chat_history
    ]
    return ChatHistoryResponse(session_id=session_id, messages=messages)
