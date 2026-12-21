"""Workspace usage and budget contracts."""

from pydantic import BaseModel, Field


class UsageReport(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: int
    estimated_cost_usd: float
    daily_budget_usd: float | None = None
    remaining_usd: float | None = None
    price_configured: bool
    note: str


class BudgetUpdateRequest(BaseModel):
    daily_budget_usd: float | None = Field(ge=0)
