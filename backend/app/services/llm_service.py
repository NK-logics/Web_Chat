"""Singleton accessor for the Groq chat model."""

from functools import lru_cache

from langchain_groq import ChatGroq

from app.core.config import get_settings
from app.core.exceptions import LLMConfigurationError


@lru_cache(maxsize=1)
def get_llm() -> ChatGroq:
    settings = get_settings()
    if not settings.GROQ_API_KEY:
        raise LLMConfigurationError(
            "GROQ_API_KEY is not set. Get a free key at https://console.groq.com/keys "
            "and set it in your .env file."
        )
    return ChatGroq(
        model=settings.GROQ_MODEL,
        api_key=settings.GROQ_API_KEY,
        temperature=settings.LLM_TEMPERATURE,
        max_tokens=settings.LLM_MAX_TOKENS,
    )
