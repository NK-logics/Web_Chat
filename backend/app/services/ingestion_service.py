"""Website ingestion: fetch -> chunk -> embed -> store in a per-session
Chroma collection.

Embeddings run locally via sentence-transformers (HuggingFaceEmbeddings), so
ingestion never depends on a paid/rate-limited embeddings API — only the
final answer-generation call goes out to Groq.
"""

import logging
import uuid

from langchain_chroma import Chroma
from langchain_community.document_loaders import WebBaseLoader
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import get_settings
from app.core.exceptions import IngestionError
from app.services.embeddings_service import get_embeddings
from app.utils.url_validator import assert_safe_public_url

logger = logging.getLogger(__name__)


def _load_documents(url: str) -> list[Document]:
    try:
        loader = WebBaseLoader(
            web_path=url,
            requests_kwargs={"timeout": get_settings().REQUEST_TIMEOUT_SECONDS},
        )
        loader.requests_per_second = 2
        documents = loader.load()
    except Exception as exc:  # noqa: BLE001 - normalize every loader failure
        raise IngestionError(f"Could not fetch content from '{url}': {exc}") from exc

    if not documents or not any(doc.page_content.strip() for doc in documents):
        raise IngestionError(
            f"No readable text content found at '{url}'. "
            "The page may be JS-rendered, behind a login, or blocking scrapers."
        )
    return documents


def _split_documents(documents: list[Document]) -> list[Document]:
    settings = get_settings()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        add_start_index=True,
    )
    chunks = splitter.split_documents(documents)
    if not chunks:
        raise IngestionError("Document was loaded but produced zero chunks after splitting.")
    return chunks


def build_vector_store(url: str) -> tuple[VectorStore, int, str]:
    """Fetch a URL, chunk it, and build an in-memory Chroma collection for it.

    Returns:
        (vector_store, chunk_count, session_id)
    """
    assert_safe_public_url(url)

    try:
        documents = _load_documents(url)
        chunks = _split_documents(documents)
    except IngestionError:
        raise
    except Exception as exc:  # noqa: BLE001 - never let an unexpected error surface as a raw 500
        raise IngestionError(f"Unexpected error while processing '{url}': {exc}") from exc

    session_id = str(uuid.uuid4())
    collection_name = f"session_{session_id.replace('-', '')}"

    try:
        vector_store = Chroma.from_documents(
            documents=chunks,
            embedding=get_embeddings(),
            collection_name=collection_name,
            # No persist_directory -> ephemeral, in-memory collection per
            # session. Keeps sessions isolated and avoids unbounded disk growth.
        )
    except Exception as exc:  # noqa: BLE001
        raise IngestionError(f"Failed to build vector index: {exc}") from exc

    logger.info("Indexed %d chunks from %s (session=%s)", len(chunks), url, session_id)
    return vector_store, len(chunks), session_id
