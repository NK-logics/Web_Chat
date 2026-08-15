"""In-memory chat session store.

A simple process-local dict is sufficient for a single-instance deployment
(matches this project's scope). For horizontal scaling this class is the
one place that would need to be swapped for a Redis-backed implementation —
everything else in the app talks to it through this same interface.
"""

import logging
import threading

from langchain_core.vectorstores import VectorStore

from app.core.config import get_settings
from app.core.exceptions import SessionNotFoundError
from app.models.session import ChatSession

logger = logging.getLogger(__name__)


class SessionStore:
    def __init__(self) -> None:
        self._sessions: dict[str, ChatSession] = {}
        self._lock = threading.Lock()

    def create(self, session_id: str, source_url: str, vector_store: VectorStore) -> ChatSession:
        settings = get_settings()
        with self._lock:
            self._evict_expired_locked(settings.SESSION_TTL_SECONDS)

            if len(self._sessions) >= settings.MAX_ACTIVE_SESSIONS:
                oldest_id = min(
                    self._sessions, key=lambda sid: self._sessions[sid].last_accessed_at
                )
                logger.info("Session capacity reached, evicting oldest session=%s", oldest_id)
                del self._sessions[oldest_id]

            session = ChatSession(session_id=session_id, source_url=source_url, vector_store=vector_store)
            self._sessions[session_id] = session
            return session

    def get(self, session_id: str) -> ChatSession:
        settings = get_settings()
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None or session.is_expired(settings.SESSION_TTL_SECONDS):
                self._sessions.pop(session_id, None)
                raise SessionNotFoundError(
                    f"Session '{session_id}' not found or expired. Please re-ingest the website."
                )
            session.touch()
            return session

    def delete(self, session_id: str) -> None:
        with self._lock:
            self._sessions.pop(session_id, None)

    def active_count(self) -> int:
        with self._lock:
            return len(self._sessions)

    def _evict_expired_locked(self, ttl_seconds: int) -> None:
        expired = [sid for sid, s in self._sessions.items() if s.is_expired(ttl_seconds)]
        for sid in expired:
            del self._sessions[sid]
        if expired:
            logger.info("Evicted %d expired session(s)", len(expired))


# Process-wide singleton. FastAPI dependency layer exposes this via a
# thin `get_session_store` accessor so it stays easy to mock in tests.
_session_store = SessionStore()


def get_session_store() -> SessionStore:
    return _session_store
