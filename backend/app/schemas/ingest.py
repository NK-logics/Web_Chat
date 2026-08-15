from pydantic import BaseModel, Field, HttpUrl


class IngestRequest(BaseModel):
    url: HttpUrl = Field(..., description="Website URL to crawl and index")


class IngestResponse(BaseModel):
    session_id: str = Field(..., description="Identifier to use for subsequent /chat calls")
    url: str
    chunks_indexed: int
    message: str = "Website indexed successfully. You can now start chatting."
