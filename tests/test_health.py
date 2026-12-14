"""Smoke test for the health endpoint schema (no live DB required)."""

from app.schemas.health import HealthResponse


def test_health_response_schema_ok() -> None:
    payload = HealthResponse(
        status="ok",
        app="Murshid",
        env="local",
        database="up",
    )
    assert payload.status == "ok"
    assert payload.database == "up"


def test_health_response_schema_degraded() -> None:
    payload = HealthResponse(
        status="degraded",
        app="Murshid",
        env="local",
        database="down",
    )
    assert payload.status == "degraded"
