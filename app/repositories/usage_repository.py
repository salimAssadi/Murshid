"""Daily usage totals and workspace budget persistence."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation, Message
from app.models.workspace_llm_settings import WorkspaceLlmSettings


class UsageRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def daily_totals(self, *, workspace_id: int, since: datetime) -> dict[str, float | int]:
        stmt = (
            select(
                func.coalesce(func.sum(Message.prompt_tokens), 0),
                func.coalesce(func.sum(Message.completion_tokens), 0),
                func.coalesce(func.sum(Message.total_tokens), 0),
                func.coalesce(func.sum(Message.latency_ms), 0),
                func.coalesce(func.sum(Message.estimated_cost_usd), 0),
            )
            .join(Conversation, Conversation.id == Message.conversation_id)
            .where(
                Conversation.workspace_id == workspace_id,
                Message.role == "assistant",
                Message.created_at >= since,
            )
        )
        prompt, completion, total, latency, cost = self.db.execute(stmt).one()
        return {
            "prompt_tokens": int(prompt or 0),
            "completion_tokens": int(completion or 0),
            "total_tokens": int(total or 0),
            "latency_ms": int(latency or 0),
            "estimated_cost_usd": float(cost or 0),
        }

    def lock_budget_row(self, workspace_id: int) -> None:
        stmt = (
            select(WorkspaceLlmSettings)
            .where(WorkspaceLlmSettings.workspace_id == workspace_id)
            .with_for_update()
        )
        self.db.execute(stmt).scalar_one_or_none()

    def get_budget(self, workspace_id: int) -> float | None:
        row = self.db.get(WorkspaceLlmSettings, workspace_id)
        if row is None or row.daily_budget_usd is None:
            return None
        return float(row.daily_budget_usd)

    def set_budget(
        self,
        *,
        workspace_id: int,
        daily_budget_usd: float | None,
        llm_model: str,
        embedding_model: str,
        embedding_dimensions: int,
        rag_top_k: int,
    ) -> None:
        row = self.db.get(WorkspaceLlmSettings, workspace_id)
        if row is None:
            row = WorkspaceLlmSettings(
                workspace_id=workspace_id,
                llm_model=llm_model,
                embedding_model=embedding_model,
                embedding_dimensions=embedding_dimensions,
                rag_top_k=rag_top_k,
            )
            self.db.add(row)
        row.daily_budget_usd = (
            None if daily_budget_usd is None else Decimal(str(daily_budget_usd))
        )
        self.db.flush()
