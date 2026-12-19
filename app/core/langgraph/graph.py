"""LangGraph agent wrapper.

The production template keeps graph construction, checkpoint access, and
invoke/resume behind one agent object. Murshid currently compiles the
governed RAG graph; tool-calling nodes can be added beside it later.
"""

from __future__ import annotations

from typing import Any

from langchain_core.messages import AnyMessage
from langgraph.graph.state import CompiledStateGraph

from app.core.langgraph.checkpoint import get_checkpointer
from app.core.langgraph.context import RagRuntimeContext
from app.core.langgraph.rag.graph import build_rag_graph


class LangGraphAgent:
    """Owns the compiled Murshid graph and thread invocation."""

    def __init__(self) -> None:
        self._graph: CompiledStateGraph | None = None

    @property
    def graph(self) -> CompiledStateGraph:
        if self._graph is None:
            self._graph = build_rag_graph(checkpointer=get_checkpointer())
        return self._graph

    def thread_config(self, thread_id: str) -> dict[str, Any]:
        return {"configurable": {"thread_id": thread_id}}

    def thread_has_memory(self, thread_id: str) -> bool:
        snapshot = self.graph.get_state(self.thread_config(thread_id))
        values = snapshot.values or {}
        return bool(values.get("messages"))

    def invoke_rag(
        self,
        *,
        question: str,
        messages: list[AnyMessage],
        thread_id: str,
        context: RagRuntimeContext,
    ) -> dict[str, Any]:
        return self.graph.invoke(
            {"question": question, "messages": messages},
            self.thread_config(thread_id),
            context=context,
        )


langgraph_agent = LangGraphAgent()
