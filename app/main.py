"""
Murshid API entrypoint.

PHP analogy: this is closest to public/index.php + RouteServiceProvider.

Senior note: the app does NOT mutate schema on startup.
Run migrations explicitly: `alembic upgrade head`
"""

from fastapi import FastAPI

from app.api.routes import health
from app.core.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        description=(
            "Enterprise Knowledge Copilot — Phase 0 (Alembic-hardened). "
            "Auth, RAG, and Agents come in later phases."
        ),
        version="0.1.0",
    )

    application.include_router(health.router)

    return application


app = create_app()
