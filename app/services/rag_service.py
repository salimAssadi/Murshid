"""RAG ask flow: Knowledge Plane graph, workspace isolation, and retrieval traces."""

from langchain_core.messages import HumanMessage
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, NotFoundError, ValidationAppError
from app.core.langgraph.context import RagRuntimeContext
from app.core.langgraph.graph import langgraph_agent
from app.core.langgraph.threads import conversation_thread_id
from app.core.tracing import run_metadata
from app.core.prompts.agent import PENDING_APPROVAL_MESSAGE
from app.models.enums import WorkspaceRole, role_at_least
from app.models.user import User
from app.repositories.agent_repository import AgentRepository
from app.repositories.chunk_repository import ChunkRepository
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.chat import (
    AskRequest,
    AskResponse,
    CitationResponse,
    ConversationResponse,
    MessageResponse,
    PendingApprovalResponse,
    RetrievalTraceResponse,
    ToolTraceItem,
)
from app.services.knowledge_plane import KnowledgePlane
from app.services.llm.config import LlmConfigService
from app.services.llm.service import LLMClient
from app.services.memory import memory_service
from app.services.usage import UsageService, estimate_cost_usd, price_model_for_runtime


class RagService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.workspaces = WorkspaceRepository(db)
        self.conversations = ConversationRepository(db)
        self.chunks = ChunkRepository(db)
        self.agent_store = AgentRepository(db)
        self.llm_config = LlmConfigService(db)
        self.usage = UsageService(db)

    def create_conversation(
        self,
        actor: User,
        workspace_id: int,
        *,
        title: str = "New conversation",
    ) -> ConversationResponse:
        self._require_membership(actor, workspace_id)
        conversation = self.conversations.create(
            workspace_id=workspace_id,
            user_id=actor.id,
            title=title.strip() or "New conversation",
        )
        self.db.commit()
        self.db.refresh(conversation)
        return ConversationResponse.model_validate(conversation)

    def list_conversations(self, actor: User, workspace_id: int) -> list[ConversationResponse]:
        self._require_membership(actor, workspace_id)
        rows = self.conversations.list_for_user(workspace_id=workspace_id, user_id=actor.id)
        return [ConversationResponse.model_validate(row) for row in rows]

    def list_messages(
        self,
        actor: User,
        workspace_id: int,
        conversation_id: int,
    ) -> list[MessageResponse]:
        self._require_membership(actor, workspace_id)
        conversation = self.conversations.get_in_workspace(
            workspace_id=workspace_id,
            conversation_id=conversation_id,
            user_id=actor.id,
        )
        if conversation is None:
            raise NotFoundError("Conversation not found")
        messages = self.conversations.list_messages(conversation_id)
        return [self._message_response(message) for message in messages]

    def ask(
        self,
        actor: User,
        workspace_id: int,
        conversation_id: int,
        payload: AskRequest,
    ) -> AskResponse:
        self._require_membership(actor, workspace_id)
        conversation = self.conversations.get_in_workspace(
            workspace_id=workspace_id,
            conversation_id=conversation_id,
            user_id=actor.id,
        )
        if conversation is None:
            raise NotFoundError("Conversation not found")

        question = payload.question.strip()
        if not question:
            raise ValidationAppError("Question cannot be empty")

        self.usage.enforce_budget(workspace_id, question=question)

        user_message = self.conversations.add_message(
            conversation_id=conversation.id,
            role="user",
            content=question,
        )

        runtime = self.llm_config.resolve_for_workspace(workspace_id)
        llm = LLMClient(runtime)
        thread_id = conversation_thread_id(
            workspace_id=workspace_id,
            user_id=actor.id,
            conversation_id=conversation.id,
        )
        messages = [HumanMessage(content=question)]
        if not langgraph_agent.thread_has_memory(thread_id):
            prior = [
                message
                for message in self.conversations.list_messages(conversation.id)
                if message.id != user_message.id
            ]
            messages = [
                *memory_service.messages_from_transcript(prior),
                HumanMessage(content=question),
            ]

        context = self._runtime_context(
            actor=actor,
            workspace_id=workspace_id,
            conversation_id=conversation.id,
            llm=llm,
            top_k=runtime.rag_top_k,
        )
        graph_output = langgraph_agent.invoke_agent(
            question=question,
            messages=messages,
            thread_id=thread_id,
            context=context,
            metadata=run_metadata(
                thread_id=thread_id,
                workspace_id=workspace_id,
                conversation_id=conversation.id,
                user_id=actor.id,
                model=runtime.llm_model,
            ),
        )
        return self._finalize_graph_turn(
            conversation=conversation,
            question=question,
            thread_id=thread_id,
            actor=actor,
            workspace_id=workspace_id,
            graph_output=graph_output,
            llm=llm,
        )

    def resume_approval(
        self,
        actor: User,
        workspace_id: int,
        approval_id: int,
        *,
        approved: bool,
    ) -> AskResponse:
        self._require_membership(actor, workspace_id)
        approval = self.agent_store.get_approval(
            workspace_id=workspace_id,
            approval_id=approval_id,
        )
        if approval is None:
            raise NotFoundError("Approval not found")
        if approval.user_id != actor.id:
            raise ForbiddenError("You cannot decide this approval")
        conversation = self.conversations.get_in_workspace(
            workspace_id=workspace_id,
            conversation_id=approval.conversation_id,
            user_id=actor.id,
        )
        if conversation is None:
            raise NotFoundError("Conversation not found")

        if approval.status != "pending":
            return self._latest_ask_response(conversation.id)

        if approved:
            question = ""
            for row in reversed(self.conversations.list_messages(conversation.id)):
                if row.role == "user":
                    question = row.content
                    break
            self.usage.enforce_budget(workspace_id, question=question)

        runtime = self.llm_config.resolve_for_workspace(workspace_id)
        llm = LLMClient(runtime)
        graph_output = langgraph_agent.resume_agent(
            thread_id=approval.thread_id,
            resume={"approved": approved, "approval_id": approval.id},
            context=self._runtime_context(
                actor=actor,
                workspace_id=workspace_id,
                conversation_id=conversation.id,
                llm=llm,
                top_k=runtime.rag_top_k,
            ),
            metadata=run_metadata(
                thread_id=approval.thread_id,
                workspace_id=workspace_id,
                conversation_id=conversation.id,
                user_id=actor.id,
                model=runtime.llm_model,
            ),
        )
        decided = "approved" if approved else "rejected"
        self.agent_store.mark_approval(approval, decided)
        for row in self.conversations.list_messages(conversation.id):
            pending = row.pending_approval
            if pending and pending.get("id") == approval.id:
                row.pending_approval = {**pending, "status": decided}
        return self._finalize_graph_turn(
            conversation=conversation,
            question="",
            thread_id=approval.thread_id,
            actor=actor,
            workspace_id=workspace_id,
            graph_output=graph_output,
            update_title=False,
            llm=llm,
        )

    def get_retrieval_trace(
        self,
        actor: User,
        workspace_id: int,
        conversation_id: int,
        message_id: int,
    ) -> RetrievalTraceResponse:
        self._require_membership(actor, workspace_id)
        conversation = self.conversations.get_in_workspace(
            workspace_id=workspace_id,
            conversation_id=conversation_id,
            user_id=actor.id,
        )
        if conversation is None:
            raise NotFoundError("Conversation not found")
        message = self.conversations.get_message(conversation_id, message_id)
        if message is None or message.retrieval_trace is None:
            raise NotFoundError("Retrieval trace not found")
        return RetrievalTraceResponse.model_validate(message.retrieval_trace)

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

    def _runtime_context(
        self,
        *,
        actor: User,
        workspace_id: int,
        conversation_id: int,
        llm: LLMClient,
        top_k: int,
    ) -> RagRuntimeContext:
        return RagRuntimeContext(
            workspace_id=workspace_id,
            user_id=actor.id,
            conversation_id=conversation_id,
            top_k=top_k,
            llm=llm,
            chunks=self.chunks,
            knowledge=KnowledgePlane(self.chunks),
            workspaces=self.workspaces,
            conversations=self.conversations,
            tickets=self.agent_store,
            approvals=self.agent_store,
            audit=self.agent_store,
        )

    def _finalize_graph_turn(
        self,
        *,
        conversation,
        question: str,
        thread_id: str,
        actor: User,
        workspace_id: int,
        graph_output: dict,
        llm: LLMClient,
        update_title: bool = True,
    ) -> AskResponse:
        interrupt_payload = _interrupt_payload(graph_output)
        pending = None
        if interrupt_payload:
            approval = self.agent_store.create_approval(
                workspace_id=workspace_id,
                user_id=actor.id,
                conversation_id=conversation.id,
                thread_id=thread_id,
                tool_name=str(interrupt_payload.get("tool_name") or "create_internal_ticket"),
                payload=interrupt_payload,
            )
            pending = {
                "id": approval.id,
                "tool_name": approval.tool_name,
                "status": approval.status,
                "payload": approval.payload,
            }
            completion = {
                "content": PENDING_APPROVAL_MESSAGE,
                "model": "hitl",
                "latency_ms": 0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
            }
            citations: list[CitationResponse] = []
            refused = False
            retrieval_payload = None
            route = graph_output.get("route") or "task"
            tool_trace = graph_output.get("tool_trace") or []
            step_limit_reached = False
        else:
            raw_citations = graph_output.get("citations") or []
            citations = [CitationResponse.model_validate(item) for item in raw_citations]
            completion = graph_output.get("completion") or {
                "content": "",
                "model": "agent",
                "latency_ms": 0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
            }
            retrieval_payload = graph_output.get("retrieval_trace")
            refused = bool(graph_output.get("refused"))
            route = graph_output.get("route")
            tool_trace = graph_output.get("tool_trace") or []
            step_limit_reached = bool(graph_output.get("step_limit_reached"))

        usage = llm.usage_snapshot()
        completion = {**completion, **usage}
        price_model = price_model_for_runtime(llm.config)
        estimated_cost = estimate_cost_usd(
            model=price_model,
            prompt_tokens=int(usage["prompt_tokens"]),
            completion_tokens=int(usage["completion_tokens"]),
        )

        assistant = self.conversations.add_message(
            conversation_id=conversation.id,
            role="assistant",
            content=completion["content"],
            citations=[c.model_dump() for c in citations],
            refused=refused,
            retrieval_trace=retrieval_payload,
            route=route,
            tool_trace=tool_trace,
            pending_approval=pending,
            step_limit_reached=step_limit_reached,
            model=completion["model"],
            prompt_tokens=completion["prompt_tokens"],
            completion_tokens=completion["completion_tokens"],
            total_tokens=completion["total_tokens"],
            latency_ms=completion["latency_ms"],
            estimated_cost_usd=estimated_cost,
        )

        if update_title and conversation.title == "New conversation" and question:
            conversation.title = question[:80]

        self.db.commit()
        self.db.refresh(assistant)

        retrieval = (
            RetrievalTraceResponse.model_validate(retrieval_payload)
            if retrieval_payload
            else None
        )
        return AskResponse(
            conversation_id=conversation.id,
            message=self._message_response(assistant),
            citations=citations,
            refused=refused,
            retrieval=retrieval,
            route=route,
            tool_trace=[ToolTraceItem.model_validate(item) for item in tool_trace],
            pending_approval=(
                PendingApprovalResponse.model_validate(pending) if pending else None
            ),
            step_limit_reached=step_limit_reached,
        )

    def _latest_ask_response(self, conversation_id: int) -> AskResponse:
        messages = self.conversations.list_messages(conversation_id)
        assistant = next((row for row in reversed(messages) if row.role == "assistant"), None)
        if assistant is None:
            raise NotFoundError("Assistant message not found")
        citations = [
            CitationResponse.model_validate(item) for item in (assistant.citations or [])
        ]
        retrieval = (
            RetrievalTraceResponse.model_validate(assistant.retrieval_trace)
            if assistant.retrieval_trace
            else None
        )
        pending = assistant.pending_approval
        return AskResponse(
            conversation_id=conversation_id,
            message=self._message_response(assistant),
            citations=citations,
            refused=bool(assistant.refused),
            retrieval=retrieval,
            route=assistant.route,
            tool_trace=[
                ToolTraceItem.model_validate(item) for item in (assistant.tool_trace or [])
            ],
            pending_approval=(
                PendingApprovalResponse.model_validate(pending) if pending else None
            ),
            step_limit_reached=bool(assistant.step_limit_reached),
        )

    @staticmethod
    def _message_response(message) -> MessageResponse:
        return MessageResponse(
            id=message.id,
            conversation_id=message.conversation_id,
            role=message.role,
            content=message.content,
            citations=message.citations,
            refused=bool(message.refused),
            retrieval_trace=message.retrieval_trace,
            route=message.route,
            tool_trace=message.tool_trace,
            pending_approval=message.pending_approval,
            step_limit_reached=bool(message.step_limit_reached),
            model=message.model,
            prompt_tokens=message.prompt_tokens,
            completion_tokens=message.completion_tokens,
            total_tokens=message.total_tokens,
            latency_ms=message.latency_ms,
            estimated_cost_usd=(
                float(message.estimated_cost_usd)
                if message.estimated_cost_usd is not None
                else None
            ),
            created_at=message.created_at,
        )


def _interrupt_payload(graph_output: dict) -> dict | None:
    interrupts = graph_output.get("__interrupt__") or []
    if not interrupts:
        return None
    first = interrupts[0]
    value = getattr(first, "value", first)
    return value if isinstance(value, dict) else {"tool_name": "create_internal_ticket"}
