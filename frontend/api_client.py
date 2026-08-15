"""Thin HTTP client wrapping the backend API. Keeps `streamlit_app.py` free
of request/response plumbing so it only deals with UI concerns."""

from dataclasses import dataclass

import httpx

from config import API_PREFIX, BACKEND_URL, REQUEST_TIMEOUT_SECONDS


class APIClientError(Exception):
    """Raised with a user-facing message extracted from a failed API response."""


@dataclass
class Source:
    content: str
    source: str | None


@dataclass
class ChatReply:
    session_id: str
    answer: str
    sources: list[Source]


def _base_url() -> str:
    return f"{BACKEND_URL}{API_PREFIX}"


def _raise_for_api_error(response: httpx.Response) -> None:
    if response.is_success:
        return
    try:
        detail = response.json().get("detail", response.text)
    except Exception:  # noqa: BLE001
        detail = response.text
    raise APIClientError(str(detail))


def check_backend_health() -> bool:
    try:
        response = httpx.get(f"{_base_url()}/health", timeout=5)
        return response.is_success
    except httpx.RequestError:
        return False


def ingest_website(url: str) -> str:
    """Ingest a website and return the new session_id."""
    try:
        response = httpx.post(
            f"{_base_url()}/ingest",
            json={"url": url},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except httpx.RequestError as exc:
        raise APIClientError(f"Could not reach the backend API: {exc}") from exc

    _raise_for_api_error(response)
    return response.json()["session_id"]


def send_chat_message(session_id: str, message: str) -> ChatReply:
    try:
        response = httpx.post(
            f"{_base_url()}/chat",
            json={"session_id": session_id, "message": message},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except httpx.RequestError as exc:
        raise APIClientError(f"Could not reach the backend API: {exc}") from exc

    _raise_for_api_error(response)
    data = response.json()
    sources = [Source(content=s["content"], source=s.get("source")) for s in data.get("sources", [])]
    return ChatReply(session_id=data["session_id"], answer=data["answer"], sources=sources)
