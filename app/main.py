"""
Murshid API entrypoint.

PHP analogy: this is closest to public/index.php + RouteServiceProvider.

Senior note: the app does NOT mutate schema on startup.
Run migrations explicitly: `alembic upgrade head`
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routes import auth, conversations, documents, health, llm_settings, workspaces
from app.core.config import get_settings
from app.core.exceptions import (
    AppError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationAppError,
)


def create_app() -> FastAPI:
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        description=(
            "Enterprise Knowledge Copilot — Phase 3 (Basic RAG Chat via LiteLLM)."
        ),
        version="0.4.0",
    )

    @application.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        status_map = {
            UnauthorizedError: 401,
            ForbiddenError: 403,
            NotFoundError: 404,
            ConflictError: 409,
            ValidationAppError: 400,
        }
        status_code = status_map.get(type(exc), 400)
        return JSONResponse(
            status_code=status_code,
            content={"detail": exc.message, "code": exc.code},
        )

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(workspaces.router)
    application.include_router(documents.router)
    application.include_router(conversations.router)
    application.include_router(llm_settings.router)

    return application


app = create_app()
