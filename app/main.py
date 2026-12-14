"""
Murshid API entrypoint.

PHP analogy: this is closest to public/index.php + RouteServiceProvider.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import health
from app.core.config import get_settings
from app.core.database import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Runs once on startup / shutdown (like AppServiceProvider boot)."""
    init_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        description=(
            "Enterprise Knowledge Copilot — Phase 0 skeleton. "
            "Auth, RAG, and Agents come in later phases."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )

    application.include_router(health.router)

    return application


app = create_app()
