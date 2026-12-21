"""Serializable RAG graph state.

``messages`` uses the LangGraph ``add_messages`` reducer so each turn
appends to the thread instead of replacing history.
"""

from __future__ import annotations

from typing import Annotated, Any, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

from app.services.llm.service import CompletionResult


class RagState(TypedDict, total=False):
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
