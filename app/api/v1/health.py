"""
Health endpoint.

First thing any deploy/load-balancer checks: is the app alive,
and can it talk to the database?
"""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    database_status: str = "down"
    try:
        db.execute(text("SELECT 1"))
        database_status = "up"
    except Exception:
        database_status = "down"

    overall = "ok" if database_status == "up" else "degraded"

    return HealthResponse(
        status=overall,  # type: ignore[arg-type]
        app=settings.app_name,
        env=settings.app_env,
        database=database_status,  # type: ignore[arg-type]
    )
