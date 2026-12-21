"""Ticket listing and human approval endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.chat import ApprovalDecisionResponse, TicketResponse
from app.services.agent_service import AgentService

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["agent"])


@router.get("/tickets", response_model=list[TicketResponse])
def list_tickets(
    workspace_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TicketResponse]:
    return AgentService(db).list_tickets(current_user, workspace_id)


@router.post("/approvals/{approval_id}/approve", response_model=ApprovalDecisionResponse)
def approve_tool(
    workspace_id: int,
    approval_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApprovalDecisionResponse:
    return AgentService(db).decide_approval(
        current_user,
        workspace_id,
        approval_id,
        approved=True,
    )


@router.post("/approvals/{approval_id}/reject", response_model=ApprovalDecisionResponse)
def reject_tool(
    workspace_id: int,
    approval_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApprovalDecisionResponse:
    return AgentService(db).decide_approval(
        current_user,
        workspace_id,
        approval_id,
        approved=False,
    )
