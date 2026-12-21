"""Estimated chat cost, daily budget checks, and workspace usage reports."""

from __future__ import annotations

import re
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import BudgetExceededError, ForbiddenError, NotFoundError
from app.models.enums import WorkspaceRole, role_at_least
from app.models.user import User
from app.repositories.usage_repository import UsageRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.usage import UsageReport
from app.services.llm.config import LlmConfigService
from app.services.llm.registry import LlmRuntimeConfig

MOCK_MODEL = "mock-llm"
MOCK_INPUT_PER_1K = 1.0
MOCK_OUTPUT_PER_1K = 2.0
_ARABIC = re.compile(r"[\u0600-\u06FF]")
USAGE_NOTE = "Embedding and MCP usage are excluded from this report and the daily budget."


def price_model_for_runtime(runtime: LlmRuntimeConfig) -> str:
    if runtime.mock_mode:
        return MOCK_MODEL
    return runtime.llm_model


def estimate_cost_usd(
    *,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
) -> float | None:
    rates = _rates_for(model)
    if rates is None:
        return None
    input_rate, output_rate = rates
    cost = (prompt_tokens / 1000) * input_rate + (completion_tokens / 1000) * output_rate
    return round(cost, 6)


def _rates_for(model: str) -> tuple[float, float] | None:
    if model == MOCK_MODEL:
        return MOCK_INPUT_PER_1K, MOCK_OUTPUT_PER_1K
    table = get_settings().llm_price_table or {}
    entry = table.get(model)
    if not isinstance(entry, dict):
        return None
    try:
        return float(entry["input_per_1k"]), float(entry["output_per_1k"])
    except (KeyError, TypeError, ValueError):
        return None


def utc_day_start(now: datetime | None = None) -> datetime:
    current = now or datetime.now(UTC)
    return datetime(current.year, current.month, current.day, tzinfo=UTC)


class UsageService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.usage = UsageRepository(db)
        self.workspaces = WorkspaceRepository(db)
        self.llm_config = LlmConfigService(db)

    def enforce_budget(self, workspace_id: int, *, question: str) -> None:
        self.usage.lock_budget_row(workspace_id)
        budget = self.usage.get_budget(workspace_id)
        if budget is None:
            return
        model = self._price_model(workspace_id)
        if estimate_cost_usd(model=model, prompt_tokens=0, completion_tokens=0) is None:
            raise BudgetExceededError(
                _message(question, missing_price=True),
                code="budget_price_missing",
            )
        spent = float(
            self.usage.daily_totals(workspace_id=workspace_id, since=utc_day_start())[
                "estimated_cost_usd"
            ]
        )
        if spent >= budget:
            raise BudgetExceededError(_message(question, missing_price=False))

    def report(self, actor: User, workspace_id: int) -> UsageReport:
        self._require_member(actor, workspace_id)
        return self._report(workspace_id)

    def set_budget(
        self,
        actor: User,
        workspace_id: int,
        daily_budget_usd: float | None,
    ) -> UsageReport:
        self._require_member(actor, workspace_id, minimum_role=WorkspaceRole.ADMIN)
        runtime = self.llm_config.resolve_for_workspace(workspace_id)
        settings = get_settings()
        self.usage.set_budget(
            workspace_id=workspace_id,
            daily_budget_usd=daily_budget_usd,
            llm_model=runtime.llm_model or settings.llm_model,
            embedding_model=runtime.embedding_model or settings.embedding_model,
            embedding_dimensions=runtime.embedding_dimensions,
            rag_top_k=runtime.rag_top_k,
        )
        self.db.commit()
        return self._report(workspace_id)

    def _report(self, workspace_id: int) -> UsageReport:
        totals = self.usage.daily_totals(workspace_id=workspace_id, since=utc_day_start())
        budget = self.usage.get_budget(workspace_id)
        model = self._price_model(workspace_id)
        price_configured = (
            estimate_cost_usd(model=model, prompt_tokens=0, completion_tokens=0) is not None
        )
        remaining = None
        if budget is not None and price_configured:
            remaining = round(max(budget - float(totals["estimated_cost_usd"]), 0), 6)
        return UsageReport(
            prompt_tokens=int(totals["prompt_tokens"]),
            completion_tokens=int(totals["completion_tokens"]),
            total_tokens=int(totals["total_tokens"]),
            latency_ms=int(totals["latency_ms"]),
            estimated_cost_usd=float(totals["estimated_cost_usd"]),
            daily_budget_usd=budget,
            remaining_usd=remaining,
            price_configured=price_configured,
            note=USAGE_NOTE,
        )

    def _price_model(self, workspace_id: int) -> str:
        return price_model_for_runtime(self.llm_config.resolve_for_workspace(workspace_id))

    def _require_member(
        self,
        actor: User,
        workspace_id: int,
        *,
        minimum_role: WorkspaceRole = WorkspaceRole.MEMBER,
    ) -> None:
        workspace = self.workspaces.get_by_id(workspace_id)
        if workspace is None:
            raise NotFoundError("Workspace not found")
        membership = self.workspaces.get_membership(workspace_id, actor.id)
        if membership is None:
            raise ForbiddenError("You are not a member of this workspace")
        if not role_at_least(membership.role, minimum_role):
            raise ForbiddenError("Insufficient workspace permissions")


def _message(question: str, *, missing_price: bool) -> str:
    arabic = bool(_ARABIC.search(question or ""))
    if missing_price:
        if arabic:
            return "لا يمكن فرض الميزانية لأن سعر النموذج غير مضبوط."
        return "The daily budget cannot be enforced because the model price is not configured."
    if arabic:
        return "بلغت هذه المساحة ميزانية الاستخدام اليومية."
    return "This workspace has reached its daily usage budget."
