"""Serializable enterprise-agent graph state."""

from __future__ import annotations

from typing import Annotated, Any, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

from app.services.llm.service import CompletionResult


class AgentState(TypedDict, total=False):
    question: str
    messages: Annotated[list[AnyMessage], add_messages]
    citations: list[dict[str, Any]]
    context: str
    completion: CompletionResult
    retrieval_query: str
    rewritten_query: str
    retrieval_trace: dict[str, Any]
    refused: bool
    decision: str
    route: str
    tool_trace: list[dict[str, Any]]
    pending_tool: dict[str, Any] | None
    observations: list[dict[str, Any]]
    step_count: int
    step_limit_reached: bool
    pending_approval: dict[str, Any] | None
