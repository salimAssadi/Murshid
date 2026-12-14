"""Persistence for workspace LLM preferences."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.workspace_llm_settings import WorkspaceLlmSettings


class LlmSettingsRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, workspace_id: int) -> WorkspaceLlmSettings | None:
        return self.db.scalar(
            select(WorkspaceLlmSettings).where(
                WorkspaceLlmSettings.workspace_id == workspace_id
            )
        )

    def upsert(
        self,
        *,
        workspace_id: int,
        llm_model: str,
        embedding_model: str,
        embedding_dimensions: int,
        rag_top_k: int,
        api_base: str | None,
        api_key: str | None,
        update_api_key: bool,
    ) -> WorkspaceLlmSettings:
        row = self.get(workspace_id)
        if row is None:
            row = WorkspaceLlmSettings(workspace_id=workspace_id)
            self.db.add(row)

        row.llm_model = llm_model
        row.embedding_model = embedding_model
        row.embedding_dimensions = embedding_dimensions
        row.rag_top_k = rag_top_k
        row.api_base = api_base
        if update_api_key:
            row.api_key = api_key
        self.db.flush()
        return row
