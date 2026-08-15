from unittest.mock import patch

from app.services import ingestion_service
from tests.conftest import DummyEmbeddings


def test_ingest_rejects_malformed_url(client):
    response = client.post("/api/v1/ingest", json={"url": "not-a-url"})
    assert response.status_code == 422


def test_ingest_rejects_localhost_url(client):
    response = client.post("/api/v1/ingest", json={"url": "http://localhost:8000/admin"})
    assert response.status_code == 400
    assert "localhost" in response.json()["detail"].lower()


def test_ingest_rejects_private_ip(client):
    response = client.post("/api/v1/ingest", json={"url": "http://192.168.1.10/"})
    assert response.status_code == 400


def test_ingest_handles_loader_failure_gracefully(client):
    with patch(
        "app.services.ingestion_service._load_documents",
        side_effect=Exception("simulated network failure"),
    ):
        response = client.post("/api/v1/ingest", json={"url": "https://example.com/"})
    assert response.status_code == 422


def test_ingest_success_creates_session(client, sample_documents, monkeypatch):
    monkeypatch.setattr(
        ingestion_service, "_load_documents", lambda url: sample_documents
    )
    monkeypatch.setattr(ingestion_service, "get_embeddings", lambda: DummyEmbeddings())

    response = client.post("/api/v1/ingest", json={"url": "https://example.com/docs"})

    assert response.status_code == 201
    body = response.json()
    assert body["session_id"]
    assert body["chunks_indexed"] >= 1
    assert body["url"] == "https://example.com/docs"
