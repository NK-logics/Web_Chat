import os

os.environ.setdefault("GROQ_API_KEY", "test-key-for-pytest")

import pytest
from fastapi.testclient import TestClient
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from app.core.config import get_settings
from app.main import app
from app.services import llm_service


class DummyEmbeddings(Embeddings):
    """Deterministic fake embeddings so tests never touch the network/ONNX model."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[float(len(t) % 7), 0.1, 0.2] for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return [float(len(text) % 7), 0.1, 0.2]


@pytest.fixture(autouse=True)
def clear_caches():
    """Reset lru_cache'd singletons between tests so mocks don't leak."""
    get_settings.cache_clear()
    llm_service.get_llm.cache_clear()
    yield
    get_settings.cache_clear()
    llm_service.get_llm.cache_clear()


@pytest.fixture
def fake_llm(monkeypatch):
    # First turn has no chat history yet, so the condense step is skipped and
    # only the answer-generation call happens — that call gets this response.
    model = FakeListChatModel(responses=["This is a mocked answer.", "mocked standalone query"])
    monkeypatch.setattr(llm_service, "get_llm", lambda: model)
    monkeypatch.setattr("app.services.rag_service.get_llm", lambda: model)
    return model


@pytest.fixture
def sample_documents() -> list[Document]:
    return [
        Document(
            page_content="LangChain is a framework for building LLM-powered applications.",
            metadata={"source": "https://example.com/docs"},
        ),
        Document(
            page_content="FastAPI is a modern, fast web framework for building APIs with Python.",
            metadata={"source": "https://example.com/docs"},
        ),
    ]


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
