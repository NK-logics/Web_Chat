from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Session id returned by /ingest")
    message: str = Field(..., min_length=1, max_length=2000, description="User's question")


class SourceChunk(BaseModel):
    content: str
    source: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    sources: list[SourceChunk] = []


class ChatHistoryMessage(BaseModel):
    role: str  # "human" | "ai"
    content: str


class ChatHistoryResponse(BaseModel):
    session_id: str
    messages: list[ChatHistoryMessage]
