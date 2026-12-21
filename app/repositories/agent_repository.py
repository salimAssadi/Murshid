"""Persistence for tickets, approvals, and tool audit rows."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.agent import InternalTicket, ToolApproval, ToolAuditLog


class AgentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_approval(
        self,
        *,
        workspace_id: int,
        user_id: int,
        conversation_id: int,
        thread_id: str,
        tool_name: str,
        payload: dict[str, Any],
    ) -> ToolApproval:
        row = ToolApproval(
            workspace_id=workspace_id,
            user_id=user_id,
            conversation_id=conversation_id,
            thread_id=thread_id,
            tool_name=tool_name,
            payload=payload,
            status="pending",
        )
        self.db.add(row)
        self.db.flush()
        return row

    def get_approval(self, *, workspace_id: int, approval_id: int) -> ToolApproval | None:
        stmt = select(ToolApproval).where(
            ToolApproval.id == approval_id,
            ToolApproval.workspace_id == workspace_id,
        )
        return self.db.scalar(stmt)

    def mark_approval(self, approval: ToolApproval, status: str) -> ToolApproval:
        approval.status = status
        approval.decided_at = datetime.now(timezone.utc)
        self.db.flush()
        return approval

    def create_ticket(
        self,
        *,
        workspace_id: int,
        user_id: int,
        conversation_id: int | None,
        approval_id: int | None,
        title: str,
        body: str,
    ) -> InternalTicket:
        existing = None
        if approval_id is not None:
            existing = self.db.scalar(
                select(InternalTicket).where(InternalTicket.approval_id == approval_id)
            )
        if existing is not None:
            return existing
        row = InternalTicket(
            workspace_id=workspace_id,
            user_id=user_id,
            conversation_id=conversation_id,
            approval_id=approval_id,
            title=title[:255],
            body=body,
            status="open",
        )
        self.db.add(row)
        self.db.flush()
        return row

    def list_tickets(self, *, workspace_id: int) -> list[InternalTicket]:
        stmt = (
            select(InternalTicket)
            .where(InternalTicket.workspace_id == workspace_id)
            .order_by(InternalTicket.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def add_audit(
        self,
        *,
        workspace_id: int,
        user_id: int,
        conversation_id: int | None,
        tool_name: str,
        arguments: dict[str, Any] | None,
        result: dict[str, Any] | None,
        status: str = "ok",
    ) -> ToolAuditLog:
        row = ToolAuditLog(
            workspace_id=workspace_id,
            user_id=user_id,
            conversation_id=conversation_id,
            tool_name=tool_name,
            arguments=arguments,
            result=result,
            status=status,
        )
        self.db.add(row)
        self.db.flush()
        return row
