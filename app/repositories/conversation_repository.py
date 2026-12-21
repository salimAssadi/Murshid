"""Conversation and message persistence."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.conversation import Conversation, Message


class ConversationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, *, workspace_id: int, user_id: int, title: str) -> Conversation:
        conversation = Conversation(
            workspace_id=workspace_id,
            user_id=user_id,
            title=title[:255],
        )
        self.db.add(conversation)
        self.db.flush()
        return conversation

    def get_in_workspace(
        self,
        *,
        workspace_id: int,
        conversation_id: int,
        user_id: int | None = None,
    ) -> Conversation | None:
        stmt = select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.workspace_id == workspace_id,
        )
        if user_id is not None:
            stmt = stmt.where(Conversation.user_id == user_id)
        return self.db.scalar(stmt)

    def list_for_user(self, *, workspace_id: int, user_id: int) -> list[Conversation]:
        stmt = (
            select(Conversation)
            .where(
                Conversation.workspace_id == workspace_id,
                Conversation.user_id == user_id,
            )
            .order_by(Conversation.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def add_message(
        self,
        *,
        conversation_id: int,
        role: str,
        content: str,
        citations: list[dict] | None = None,
        refused: bool = False,
        retrieval_trace: dict | None = None,
        route: str | None = None,
        tool_trace: list[dict] | None = None,
        pending_approval: dict | None = None,
        step_limit_reached: bool = False,
        model: str | None = None,
        prompt_tokens: int | None = None,
        completion_tokens: int | None = None,
        total_tokens: int | None = None,
        latency_ms: int | None = None,
        estimated_cost_usd: float | None = None,
    ) -> Message:
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            citations=citations,
            refused=refused,
            retrieval_trace=retrieval_trace,
            route=route,
            tool_trace=tool_trace,
            pending_approval=pending_approval,
            step_limit_reached=step_limit_reached,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency_ms=latency_ms,
            estimated_cost_usd=estimated_cost_usd,
        )
        self.db.add(message)
        self.db.flush()
        return message

    def get_message(self, conversation_id: int, message_id: int) -> Message | None:
        stmt = select(Message).where(
            Message.conversation_id == conversation_id,
            Message.id == message_id,
        )
        return self.db.scalar(stmt)

    def list_messages(self, conversation_id: int) -> list[Message]:
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def get_with_messages(self, conversation_id: int) -> Conversation | None:
        stmt = (
            select(Conversation)
            .options(joinedload(Conversation.messages))
            .where(Conversation.id == conversation_id)
        )
        return self.db.scalars(stmt).unique().first()
