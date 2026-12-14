"""Workspace LLM preferences + provider/model catalogs."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.llm_settings import (
    LlmModelCatalogItem,
    LlmProviderCatalogItem,
    WorkspaceLlmSettingsResponse,
    WorkspaceLlmSettingsUpdate,
)
from app.services.llm_config_service import LlmConfigService

router = APIRouter(tags=["llm-settings"])


@router.get("/llm/providers", response_model=list[LlmProviderCatalogItem])
def list_llm_providers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[LlmProviderCatalogItem]:
    _ = current_user
    return LlmConfigService(db).provider_catalog()


@router.get("/llm/models", response_model=list[LlmModelCatalogItem])
def list_llm_models(
    kind: str | None = Query(default=None, pattern="^(chat|embedding)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[LlmModelCatalogItem]:
    _ = current_user
    return LlmConfigService(db).model_catalog(kind=kind)


@router.get(
    "/workspaces/{workspace_id}/llm-settings",
    response_model=WorkspaceLlmSettingsResponse,
)
def get_workspace_llm_settings(
    workspace_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkspaceLlmSettingsResponse:
    return LlmConfigService(db).get_settings_response(current_user, workspace_id)


@router.patch(
    "/workspaces/{workspace_id}/llm-settings",
    response_model=WorkspaceLlmSettingsResponse,
)
def update_workspace_llm_settings(
    workspace_id: int,
    payload: WorkspaceLlmSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkspaceLlmSettingsResponse:
    return LlmConfigService(db).update_settings(current_user, workspace_id, payload)
