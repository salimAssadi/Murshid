"""Conversation memory helpers for the agent runtime.

Short-term memory lives in LangGraph checkpoints. The product transcript
in ``messages`` remains the UI source of truth and can rehydrate a thread
when checkpoints are empty. Long-term Store memory comes in a later lesson.
"""

from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage

from app.models.conversation import Message


class MemoryService:
    """Bridge product transcripts into LangGraph thread messages."""

    def messages_from_transcript(
        self,
        rows: list[Message],
    ) -> list[HumanMessage | AIMessage]:
        converted: list[HumanMessage | AIMessage] = []
        for row in rows:
            if row.role == "assistant":
                converted.append(AIMessage(content=row.content))
            elif row.role == "user":
                converted.append(HumanMessage(content=row.content))
        return converted


memory_service = MemoryService()
