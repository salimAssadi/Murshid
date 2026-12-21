"""Tickets, approvals, and MCP exposure for the enterprise agent."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.langgraph.context import RagRuntimeContext
from app.core.langgraph.tools.registry import search_docs
from app.models.enums import WorkspaceRole, role_at_least
from app.models.user import User
from app.repositories.agent_repository import AgentRepository
from app.repositories.chunk_repository import ChunkRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.chat import ApprovalDecisionResponse, TicketResponse
from app.services.knowledge_plane import KnowledgePlane
from app.services.llm.config import LlmConfigService
from app.services.llm.service import LLMClient
from app.services.rag_service import RagService


class _StaticRuntime:
    """Minimal runtime stand-in so MCP can reuse the same tool functions."""

    def __init__(self, context: RagRuntimeContext, store: Any = None) -> None:
        self.context = context
        self.store = store


class AgentService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.workspaces = WorkspaceRepository(db)
        self.chunks = ChunkRepository(db)
        self.agent_store = AgentRepository(db)
        self.llm_config = LlmConfigService(db)
        self.rag = RagService(db)

    def list_tickets(self, actor: User, workspace_id: int) -> list[TicketResponse]:
        self._require_membership(actor, workspace_id)
        rows = self.agent_store.list_tickets(workspace_id=workspace_id)
        return [TicketResponse.model_validate(row) for row in rows]

    def decide_approval(
        self,
        actor: User,
        workspace_id: int,
        approval_id: int,
        *,
        approved: bool,
    ) -> ApprovalDecisionResponse:
        self._require_membership(actor, workspace_id)
        approval = self.agent_store.get_approval(
            workspace_id=workspace_id,
            approval_id=approval_id,
        )
        if approval is None:
            raise NotFoundError("Approval not found")
        already_decided = approval.status != "pending"
        result = self.rag.resume_approval(
            actor,
            workspace_id,
            approval_id,
            approved=approved,
        )
        refreshed = self.agent_store.get_approval(
            workspace_id=workspace_id,
            approval_id=approval_id,
        )
        tickets = self.agent_store.list_tickets(workspace_id=workspace_id)
        ticket = next((row for row in tickets if row.approval_id == approval_id), None)
        status = refreshed.status if refreshed is not None else approval.status
        if already_decided:
            status = approval.status
        return ApprovalDecisionResponse(
            id=approval_id,
            status=status,
            tool_name=approval.tool_name,
            ticket=TicketResponse.model_validate(ticket) if ticket else None,
            message=result.message,
        )

    def handle_mcp(self, actor: User, payload: dict[str, Any]) -> dict[str, Any]:
        request_id = payload.get("id")
        method = payload.get("method")
        if payload.get("jsonrpc") != "2.0" or not method:
            return _rpc_error(request_id, -32600, "Invalid JSON-RPC request")
        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "tools": [
                        {
                            "name": "search_docs",
                            "description": "Search workspace documents through the Knowledge Plane.",
                        }
                    ]
                },
            }
        if method != "tools/call":
            return _rpc_error(request_id, -32601, "Method not found")

        params = payload.get("params") or {}
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if name != "search_docs":
            return _rpc_error(request_id, -32601, "Unknown tool")
        workspace_id = arguments.get("workspace_id")
        query = str(arguments.get("query") or "").strip()
        if not isinstance(workspace_id, int) or not query:
            return _rpc_error(request_id, -32602, "workspace_id and query are required")

        try:
            self._require_membership(actor, workspace_id)
        except (ForbiddenError, NotFoundError) as exc:
            return _rpc_error(request_id, -32003, exc.message)

        runtime = self.llm_config.resolve_for_workspace(workspace_id)
        context = RagRuntimeContext(
            workspace_id=workspace_id,
            user_id=actor.id,
            conversation_id=0,
            top_k=runtime.rag_top_k,
            llm=LLMClient(runtime),
            chunks=self.chunks,
            knowledge=KnowledgePlane(self.chunks),
            workspaces=self.workspaces,
            tickets=self.agent_store,
            audit=self.agent_store,
        )
        result = search_docs(
            {"query": query},
            _StaticRuntime(context),  # type: ignore[arg-type]
        )
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "content": result.get("content"),
                "citations": result.get("citations") or [],
                "workspace_id": workspace_id,
            },
        }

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


def _rpc_error(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"code": code, "message": message},
    }
