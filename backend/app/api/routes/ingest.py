import logging

from fastapi import APIRouter, HTTPException, status

from app.api.deps import SessionStoreDep
from app.core.exceptions import IngestionError, InvalidURLError
from app.schemas.ingest import IngestRequest, IngestResponse
from app.services.ingestion_service import build_vector_store

logger = logging.getLogger(__name__)
router = APIRouter(tags=["ingest"])


@router.post("/ingest", response_model=IngestResponse, status_code=status.HTTP_201_CREATED)
def ingest_website(payload: IngestRequest, session_store: SessionStoreDep) -> IngestResponse:
    url = str(payload.url)
    try:
        vector_store, chunk_count, session_id = build_vector_store(url)
    except InvalidURLError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.message) from exc
    except IngestionError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=exc.message) from exc

    session_store.create(session_id=session_id, source_url=url, vector_store=vector_store)

    return IngestResponse(session_id=session_id, url=url, chunks_indexed=chunk_count)
