"""Health check response schema."""

from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"] = Field(description="Overall service status")
    app: str = Field(description="Application name")
    env: str = Field(description="Runtime environment")
    database: Literal["up", "down"] = Field(description="Database connectivity")
