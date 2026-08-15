from langchain_chroma import Chroma

from app.services.session_service import get_session_store
from tests.conftest import DummyEmbeddings


def test_chat_returns_404_for_unknown_session(client):
    response = client.post(
        "/api/v1/chat", json={"session_id": "unknown-session", "message": "hello"}
    )
    assert response.status_code == 404


def test_chat_rejects_empty_message(client):
    response = client.post("/api/v1/chat", json={"session_id": "irrelevant", "message": ""})
    assert response.status_code == 422


def test_chat_full_flow_with_mocked_llm(client, fake_llm, sample_documents):
    # Seed a session directly, bypassing the real (network-dependent) ingest path.
    vector_store = Chroma.from_documents(
        documents=sample_documents,
        embedding=DummyEmbeddings(),
        collection_name="test_collection",
    )
    store = get_session_store()
    session = store.create(
        session_id="test-session-123", source_url="https://example.com", vector_store=vector_store
    )

    response = client.post(
        "/api/v1/chat",
        json={"session_id": "test-session-123", "message": "What is FastAPI?"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["session_id"] == "test-session-123"
    assert body["answer"] == "This is a mocked answer."
    assert len(body["sources"]) > 0

    # Second turn should now have chat history available for the condense step.
    assert len(session.chat_history) == 2

    history_response = client.get("/api/v1/chat/test-session-123/history")
    assert history_response.status_code == 200
    messages = history_response.json()["messages"]
    assert len(messages) == 2
    assert messages[0]["role"] == "human"
    assert messages[1]["role"] == "ai"
