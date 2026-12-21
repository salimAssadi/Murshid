"""MCP channel over the same workspace-authorized search_docs tool."""

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services.agent_service import AgentService

router = APIRouter(tags=["mcp"])


@router.post("/mcp")
def mcp_endpoint(
    payload: dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return AgentService(db).handle_mcp(current_user, payload)
