"""In-process domain model for a single chat session.

Deliberately a plain dataclass (not a pydantic schema): it holds live objects
(vector store handle, LangChain message objects) that are internal runtime
state, never serialized directly over the wire.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone

from langchain_core.messages import BaseMessage
from langchain_core.vectorstores import VectorStore


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class ChatSession:
    session_id: str
    source_url: str
    vector_store: VectorStore
    chat_history: list[BaseMessage] = field(default_factory=list)
    created_at: datetime = field(default_factory=_utcnow)
    last_accessed_at: datetime = field(default_factory=_utcnow)

    def touch(self) -> None:
        self.last_accessed_at = _utcnow()

    def is_expired(self, ttl_seconds: int) -> bool:
        age = (_utcnow() - self.last_accessed_at).total_seconds()
        return age > ttl_seconds
