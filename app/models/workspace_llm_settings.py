"""Per-workspace LLM preferences.

Prefer env/vault for secrets. Optional api_key override is for custom
OpenAI-compatible / LiteLLM Proxy endpoints and is never returned by the API.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.workspace import Workspace


class WorkspaceLlmSettings(Base):
    __tablename__ = "workspace_llm_settings"

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        primary_key=True,
    )
    llm_model: Mapped[str] = mapped_column(String(120))
    embedding_model: Mapped[str] = mapped_column(String(120))
    embedding_dimensions: Mapped[int] = mapped_column(Integer)
    rag_top_k: Mapped[int] = mapped_column(Integer)
    # e.g. http://localhost:4000 or http://vllm:8000/v1
    api_base: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # Optional override; prefer env keys when possible.
    api_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    daily_budget_usd: Mapped[float | None] = mapped_column(Numeric(12, 6), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    workspace: Mapped[Workspace] = relationship(back_populates="llm_settings")
