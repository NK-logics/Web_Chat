from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str = "ok"
    app_name: str
    version: str
    environment: str


class ErrorResponse(BaseModel):
    detail: str
