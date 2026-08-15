"""Singleton accessor for the embeddings model.

Uses FastEmbed (ONNX Runtime under the hood) instead of the more common
sentence-transformers/torch stack. Functionally equivalent quality for this
use case, but ~50MB of dependencies instead of several GB of
torch+CUDA libraries, no GPU drivers required, and faster cold starts —
all of which matter for a container you actually want to ship.

The model weights are downloaded from Hugging Face on first use and cached
under FASTEMBED_CACHE_DIR (or ~/.cache/fastembed by default); no API key
is required.
"""

from functools import lru_cache

from langchain_community.embeddings import FastEmbedEmbeddings

from app.core.config import get_settings


@lru_cache(maxsize=1)
def get_embeddings() -> FastEmbedEmbeddings:
    settings = get_settings()
    return FastEmbedEmbeddings(model_name=settings.EMBEDDING_MODEL)
