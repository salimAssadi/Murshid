"""
Resolve LLM runtime config for a workspace.

Priority for models/top_k/api_base: workspace DB → environment defaults.
API key: workspace override → provider env key (never returned in responses).
"""

from __future__ import annotations

import os

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationAppError
from app.services.llm.registry import (
    PROVIDER_PREFIXES,
    LlmRuntimeConfig,
    catalog_provider_id,
    is_gateway_model_id,
    list_model_catalog,
    list_provider_catalog,
    public_model_id,
    spec_for_model_prefix,
)
from app.models.enums import WorkspaceRole, role_at_least
from app.models.user import User
from app.repositories.llm_settings_repository import LlmSettingsRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.llm_settings import (
    LlmModelCatalogItem,
    LlmProviderCatalogItem,
    WorkspaceLlmSettingsResponse,
    WorkspaceLlmSettingsUpdate,
)


class LlmConfigService:
    # Must match Vector(N) column created by migration 0004 until we support resize.
    SUPPORTED_EMBEDDING_DIMENSIONS = frozenset({1536})

    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()
        self.workspaces = WorkspaceRepository(db)
        self.llm_settings = LlmSettingsRepository(db)

    def resolve_for_workspace(self, workspace_id: int) -> LlmRuntimeConfig:
        row = self.llm_settings.get(workspace_id)
        if row is None:
            return self._defaults(source="defaults")

        api_base = row.api_base or self._env_api_base_for_model(row.llm_model)
        api_key = row.api_key or self._env_api_key_for_model(row.llm_model)
        return LlmRuntimeConfig(
            llm_model=public_model_id(row.llm_model),
            embedding_model=public_model_id(row.embedding_model),
            embedding_dimensions=row.embedding_dimensions,
            rag_top_k=row.rag_top_k,
            mock_mode=self.settings.llm_mock_mode,
            source="workspace",
            api_base=api_base,
            api_key=api_key,
        )

    def get_settings_response(
        self,
        actor: User,
        workspace_id: int,
    ) -> WorkspaceLlmSettingsResponse:
        self._require_membership(actor, workspace_id)
        row = self.llm_settings.get(workspace_id)
        cfg = self.resolve_for_workspace(workspace_id)
        chat_provider = catalog_provider_id(cfg.llm_model, cfg.api_base)
        embedding_provider = catalog_provider_id(cfg.embedding_model, cfg.api_base)
        spec = spec_for_model_prefix(
            "openai" if chat_provider == "openai_compatible" else chat_provider
        )
        return WorkspaceLlmSettingsResponse(
            workspace_id=workspace_id,
            llm_model=cfg.llm_model,
            embedding_model=cfg.embedding_model,
            embedding_dimensions=cfg.embedding_dimensions,
            rag_top_k=cfg.rag_top_k,
            mock_mode=cfg.mock_mode,
            source=cfg.source,
            chat_provider=chat_provider,
            embedding_provider=embedding_provider,
            api_base=cfg.api_base,
            has_api_key=bool(row and row.api_key) or bool(cfg.api_key),
            resolved_env_key=spec.env_key if spec else None,
        )

    def update_settings(
        self,
        actor: User,
        workspace_id: int,
        payload: WorkspaceLlmSettingsUpdate,
    ) -> WorkspaceLlmSettingsResponse:
        self._require_membership(
            actor,
            workspace_id,
            minimum_role=WorkspaceRole.ADMIN,
        )
        current = self.resolve_for_workspace(workspace_id)
        row = self.llm_settings.get(workspace_id)

        llm_model = (payload.llm_model or current.llm_model).strip()
        embedding_model = (payload.embedding_model or current.embedding_model).strip()
        embedding_dimensions = (
            payload.embedding_dimensions
            if payload.embedding_dimensions is not None
            else current.embedding_dimensions
        )
        rag_top_k = (
            payload.rag_top_k if payload.rag_top_k is not None else current.rag_top_k
        )

        if "api_base" in payload.model_fields_set:
            api_base = payload.api_base
        elif row is not None:
            api_base = row.api_base
        else:
            api_base = None

        update_api_key = "api_key" in payload.model_fields_set
        if update_api_key:
            raw = payload.api_key
            api_key = None if raw is None or raw.strip() == "" else raw.strip()
        else:
            api_key = row.api_key if row is not None else None

        llm_model = public_model_id(llm_model)
        embedding_model = public_model_id(embedding_model)

        self._validate_model(llm_model, kind="chat", api_base=api_base)
        self._validate_model(embedding_model, kind="embedding", api_base=api_base)
        self._validate_endpoint(llm_model, api_base=api_base, api_key=api_key)

        if embedding_dimensions not in self.SUPPORTED_EMBEDDING_DIMENSIONS:
            raise ValidationAppError(
                f"embedding_dimensions={embedding_dimensions} is not supported yet. "
                f"Allowed: {sorted(self.SUPPORTED_EMBEDDING_DIMENSIONS)}"
            )
        if rag_top_k < 1 or rag_top_k > 20:
            raise ValidationAppError("rag_top_k must be between 1 and 20")

        self.llm_settings.upsert(
            workspace_id=workspace_id,
            llm_model=llm_model,
            embedding_model=embedding_model,
            embedding_dimensions=embedding_dimensions,
            rag_top_k=rag_top_k,
            api_base=api_base,
            api_key=api_key,
            update_api_key=update_api_key,
        )
        self.db.commit()
        return self.get_settings_response(actor, workspace_id)

    def provider_catalog(self) -> list[LlmProviderCatalogItem]:
        items: list[LlmProviderCatalogItem] = []
        for spec in list_provider_catalog():
            items.append(
                LlmProviderCatalogItem(
                    id=spec.id,
                    display_name=spec.display_name,
                    litellm_prefix=spec.litellm_prefix,
                    env_key=spec.env_key,
                    env_api_base_key=spec.env_api_base_key,
                    chat_models=list(spec.chat_models),
                    embedding_models=list(spec.embedding_models),
                    requires_api_base=spec.requires_api_base,
                    supports_custom_api_base=spec.supports_custom_api_base,
                    docs_url=spec.docs_url,
                    notes=spec.notes,
                )
            )
        return items

    def model_catalog(self, *, kind: str | None = None) -> list[LlmModelCatalogItem]:
        items = list_model_catalog()
        if kind:
            items = [item for item in items if item.kind == kind]
        return [
            LlmModelCatalogItem(
                model=item.model,
                provider_id=item.provider_id,
                kind=item.kind,
            )
            for item in items
        ]

    def _defaults(self, *, source: str) -> LlmRuntimeConfig:
        model = self.settings.llm_model
        api_base = self._env_api_base_for_model(model)
        return LlmRuntimeConfig(
            llm_model=public_model_id(model),
            embedding_model=public_model_id(self.settings.embedding_model),
            embedding_dimensions=self.settings.embedding_dimensions,
            rag_top_k=self.settings.rag_top_k,
            mock_mode=self.settings.llm_mock_mode,
            source=source,
            api_base=self._env_api_base_for_model(model),
            api_key=self._env_api_key_for_model(model),
        )

    def _validate_model(
        self,
        model: str,
        *,
        kind: str,
        api_base: str | None = None,
    ) -> None:
        if not model:
            raise ValidationAppError(f"Invalid {kind} model '{model}'.")
        if is_gateway_model_id(model):
            if not api_base:
                raise ValidationAppError(
                    f"Gateway {kind} model '{model}' requires api_base "
                    "(OpenAI-compatible URL such as http://127.0.0.1:20128/v1)."
                )
            return
        if "/" not in model:
            raise ValidationAppError(
                f"Invalid {kind} model '{model}'. Use provider/model "
                "(example: openai/gpt-4o-mini or litellm_proxy/my-model)."
            )
        prefix = model.split("/", 1)[0].strip().lower()
        if prefix not in PROVIDER_PREFIXES:
            raise ValidationAppError(
                f"Unknown provider prefix '{prefix}'. "
                f"Supported: {', '.join(sorted(PROVIDER_PREFIXES))}"
            )

    def _validate_endpoint(
        self,
        model: str,
        *,
        api_base: str | None,
        api_key: str | None,
    ) -> None:
        public = public_model_id(model)
        prefix = public.split("/", 1)[0].strip().lower() if "/" in public else "openai"
        gateway = is_gateway_model_id(public)
        # OpenAI-compatible / proxy need a base URL either on workspace or env.
        needs_base = gateway or prefix in {"litellm_proxy"} or (
            prefix == "openai"
            and api_base is not None
            and "api.openai.com" not in (api_base or "")
        )
        if gateway and not (api_base or "").strip():
            raise ValidationAppError(
                "OpenAI-compatible gateway models require api_base."
            )
        # litellm_proxy always needs a base
        if prefix == "litellm_proxy":
            resolved_base = api_base or self._env_api_base_for_model(model)
            if not resolved_base:
                raise ValidationAppError(
                    "litellm_proxy requires api_base "
                    "(workspace llm-settings or LITELLM_PROXY_API_BASE)."
                )

        # If caller explicitly uses custom openai base without key anywhere — warn soft:
        # OpenAI-compatible endpoints require a key; allow env or workspace.
        if gateway or prefix in {"openai", "litellm_proxy"}:
            resolved_key = api_key or self._env_api_key_for_model(model)
            resolved_base = api_base or self._env_api_base_for_model(model)
            if resolved_base and not resolved_key and not self.settings.llm_mock_mode:
                # Still allow save; runtime will fail clearly. Prefer explicit message on save
                # only when litellm_proxy (always needs auth typically).
                if prefix == "litellm_proxy":
                    raise ValidationAppError(
                        "litellm_proxy requires an api_key "
                        "(workspace llm-settings.api_key or LITELLM_PROXY_API_KEY)."
                    )
        _ = needs_base

    def _env_api_key_for_model(self, model: str) -> str | None:
        public = public_model_id(model)
        prefix = "openai" if is_gateway_model_id(public) else (
            public.split("/", 1)[0].strip().lower() if "/" in public else "openai"
        )
        spec = spec_for_model_prefix(prefix)
        if spec is None or spec.env_key is None:
            return None
        mapping = {
            "OPENAI_API_KEY": self.settings.openai_api_key,
            "ANTHROPIC_API_KEY": self.settings.anthropic_api_key,
            "GEMINI_API_KEY": self.settings.gemini_api_key,
            "GROQ_API_KEY": self.settings.groq_api_key,
            "COHERE_API_KEY": self.settings.cohere_api_key,
            "LITELLM_PROXY_API_KEY": self.settings.litellm_proxy_api_key,
        }
        return mapping.get(spec.env_key) or os.environ.get(spec.env_key) or None

    def _env_api_base_for_model(self, model: str) -> str | None:
        public = public_model_id(model)
        prefix = "openai" if is_gateway_model_id(public) else (
            public.split("/", 1)[0].strip().lower() if "/" in public else "openai"
        )
        spec = spec_for_model_prefix(prefix)
        if spec is None or spec.env_api_base_key is None:
            return None
        mapping = {
            "OPENAI_API_BASE": self.settings.openai_api_base,
            "LITELLM_PROXY_API_BASE": self.settings.litellm_proxy_api_base,
            "OLLAMA_API_BASE": self.settings.ollama_api_base,
        }
        value = mapping.get(spec.env_api_base_key) or os.environ.get(spec.env_api_base_key)
        return value.strip().rstrip("/") if value else None

    def _require_membership(
        self,
        user: User,
        workspace_id: int,
        *,
        minimum_role: WorkspaceRole = WorkspaceRole.MEMBER,
    ):
        workspace = self.workspaces.get_by_id(workspace_id)
        if workspace is None:
            raise NotFoundError("Workspace not found")
        membership = self.workspaces.get_membership(workspace_id, user.id)
        if membership is None:
            raise ForbiddenError("You are not a member of this workspace")
        if not role_at_least(membership.role, minimum_role):
            raise ForbiddenError("Insufficient workspace permissions")
        return membership
