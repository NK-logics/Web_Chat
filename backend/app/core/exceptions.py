"""Domain-specific exceptions, decoupled from HTTP so services stay framework-agnostic."""


class AppError(Exception):
    """Base class for all expected application errors."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class InvalidURLError(AppError):
    """Raised when a supplied website URL is malformed or unreachable."""


class IngestionError(AppError):
    """Raised when a website could not be loaded, parsed, or indexed."""


class SessionNotFoundError(AppError):
    """Raised when a chat session_id does not exist or has expired."""


class LLMConfigurationError(AppError):
    """Raised when required LLM provider configuration (e.g. API key) is missing."""
