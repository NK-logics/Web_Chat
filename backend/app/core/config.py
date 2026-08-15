"""
Centralized application configuration.

All runtime configuration is sourced from environment variables (or a `.env`
file in local development) via pydantic-settings. Nothing is hardcoded so the
same image can be promoted across dev/staging/prod by changing env vars only.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- App metadata ---
    APP_NAME: str = "Chat With Website API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = False

    # --- API ---
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list[str] = ["*"]

    # --- LLM provider (Groq) ---
    GROQ_API_KEY: str = Field(default="", description="API key for Groq inference")
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    LLM_TEMPERATURE: float = 0.2
    LLM_MAX_TOKENS: int = 1024

    # --- Embeddings (local ONNX via FastEmbed - free, no API key, no torch/GPU needed) ---
    EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"

    # --- Ingestion / chunking ---
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 150
    MAX_RETRIEVED_CHUNKS: int = 4
    REQUEST_TIMEOUT_SECONDS: int = 20

    # --- Vector store ---
    CHROMA_PERSIST_DIR: str = "./data/chroma"

    # --- Session store ---
    SESSION_TTL_SECONDS: int = 60 * 60  # 1 hour of inactivity before eviction
    MAX_ACTIVE_SESSIONS: int = 200

    @field_validator("GROQ_API_KEY")
    @classmethod
    def _warn_if_missing_key(cls, v: str) -> str:
        # Intentionally not raising here: keeps `import app.main` safe for
        # tooling/tests. The dependency layer enforces presence at request time.
        return v


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached settings accessor so we parse the environment exactly once."""
    return Settings()
