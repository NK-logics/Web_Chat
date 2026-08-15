import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import chat, health, ingest
from app.core.config import get_settings
from app.core.logging import configure_logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    settings = get_settings()
    logger.info(
        "Starting %s v%s [%s]",
        settings.APP_NAME,
        settings.APP_VERSION,
        settings.ENVIRONMENT,
    )
    yield
    logger.info("Shutting down %s", settings.APP_NAME)


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="Production-style Retrieval-Augmented Generation API for chatting with any website.",
        lifespan=lifespan,
    )

    app.include_router(
    health.router,
    prefix=settings.API_V1_PREFIX,
    )

    app.include_router(
    ingest.router,
    prefix=settings.API_V1_PREFIX,
    )

    app.include_router(
    chat.router,
    prefix=settings.API_V1_PREFIX,
    )

    return app


app = create_app()