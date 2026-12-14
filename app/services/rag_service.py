"""RAG ask flow: retrieve workspace chunks then generate via LiteLLM."""

from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, NotFoundError, ValidationAppError
from app.models.enums import WorkspaceRole, role_at_least
from app.models.user import User
from app.repositories.chunk_repository import ChunkRepository
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.chat import (
    AskRequest,
    AskResponse,
    CitationResponse,
    ConversationResponse,
    MessageResponse,
)
from app.services.llm_client import LLMClient
from app.services.llm_config_service import LlmConfigService


class RagService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.workspaces = WorkspaceRepository(db)
        self.conversations = ConversationRepository(db)
        self.chunks = ChunkRepository(db)
        self.llm_config = LlmConfigService(db)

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

        self.conversations.add_message(
            conversation_id=conversation.id,
            role="user",
            content=question,
        )

        runtime = self.llm_config.resolve_for_workspace(workspace_id)
        llm = LLMClient(runtime)

        query_embedding = llm.embed_texts([question])[0]
        retrieved = self.chunks.similarity_search(
            workspace_id=workspace_id,
            query_embedding=query_embedding,
            top_k=runtime.rag_top_k,
        )

        citations = [
            CitationResponse(
                chunk_id=chunk.id,
                document_id=chunk.document_id,
                filename=chunk.document.filename if chunk.document else "unknown",
                page_number=chunk.page_number,
                snippet=chunk.content[:280],
            )
            for chunk in retrieved
        ]

        context_blocks: list[str] = []
        for index, chunk in enumerate(retrieved, start=1):
            filename = chunk.document.filename if chunk.document else "unknown"
            page = f", page {chunk.page_number}" if chunk.page_number else ""
            context_blocks.append(
                f"[{index}] ({filename}{page})\n{chunk.content}"
            )
        context = "\n\n".join(context_blocks) if context_blocks else "No sources found."

        system_prompt = (
            "You are Murshid, an enterprise knowledge assistant. "
            "Answer ONLY using the provided sources. "
            "Cite sources with [n] markers. "
            "If the sources are insufficient, say you don't have enough information "
            "in the current documents."
        )
        user_prompt = (
            f"Sources:\n{context}\n\n"
            f"Question: {question}\n\n"
            "Answer in the same language as the question when possible."
        )

        completion = llm.complete(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]
        )

        assistant = self.conversations.add_message(
            conversation_id=conversation.id,
            role="assistant",
            content=completion["content"],
            citations=[c.model_dump() for c in citations],
            model=completion["model"],
            prompt_tokens=completion["prompt_tokens"],
            completion_tokens=completion["completion_tokens"],
            total_tokens=completion["total_tokens"],
            latency_ms=completion["latency_ms"],
        )

        if conversation.title == "New conversation":
            conversation.title = question[:80]

        self.db.commit()
        self.db.refresh(assistant)

        return AskResponse(
            conversation_id=conversation.id,
            message=self._message_response(assistant),
            citations=citations,
        )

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

    @staticmethod
    def _message_response(message) -> MessageResponse:
        return MessageResponse(
            id=message.id,
            conversation_id=message.conversation_id,
            role=message.role,
            content=message.content,
            citations=message.citations,
            model=message.model,
            prompt_tokens=message.prompt_tokens,
            completion_tokens=message.completion_tokens,
            total_tokens=message.total_tokens,
            latency_ms=message.latency_ms,
            created_at=message.created_at,
        )
