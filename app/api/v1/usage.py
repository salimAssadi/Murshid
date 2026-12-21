"""Workspace usage report and daily budget endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.usage import BudgetUpdateRequest, UsageReport
from app.services.usage import UsageService

router = APIRouter(prefix="/workspaces/{workspace_id}/usage", tags=["usage"])


@router.get("", response_model=UsageReport)
def get_usage(
    workspace_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UsageReport:
    return UsageService(db).report(current_user, workspace_id)


@router.patch("/budget", response_model=UsageReport)
def update_budget(
    workspace_id: int,
    payload: BudgetUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UsageReport:
    return UsageService(db).set_budget(
        current_user,
        workspace_id,
        payload.daily_budget_usd,
    )
