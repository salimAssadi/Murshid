"""
Murshid API entrypoint.

PHP analogy: this is closest to public/index.php + RouteServiceProvider.

Senior note: the app does NOT mutate schema on startup.
Run migrations explicitly: `alembic upgrade head`
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.v1.api import api_router
from app.core.config import get_settings
from app.core.exceptions import (
    AppError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationAppError,
)
from app.core.langgraph.checkpoint import close_checkpointer, setup_checkpointer


@asynccontextmanager
async def lifespan(_application: FastAPI) -> AsyncIterator[None]:
    setup_checkpointer()
    yield
    close_checkpointer()


def create_app() -> FastAPI:
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        description=(
            "Enterprise Knowledge Agent — Phase 3 complete, Agent Runtime foundation."
        ),
        version="0.4.0",
        lifespan=lifespan,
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

    application.include_router(api_router)

    return application


app = create_app()
