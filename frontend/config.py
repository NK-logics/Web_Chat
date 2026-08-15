"""Frontend-side configuration, sourced from environment variables."""

import os

BACKEND_URL: str = os.getenv("BACKEND_URL", "http://localhost:8000")
API_PREFIX: str = "/api/v1"
REQUEST_TIMEOUT_SECONDS: int = int(os.getenv("FRONTEND_REQUEST_TIMEOUT", "60"))
