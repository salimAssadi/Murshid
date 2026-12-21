"""LangGraph agent wrapper.

The production template keeps graph construction, checkpoint access, and
invoke/resume behind one agent object. Murshid compiles a conversational
tool-calling graph. Workspace documents are reached through search_docs.
"""

from __future__ import annotations

from typing import Any

from langchain_core.messages import AnyMessage
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

from app.core.langgraph.agent.graph import build_agent_graph
from app.core.langgraph.checkpoint import get_checkpointer
from app.core.langgraph.context import RagRuntimeContext
from app.core.langgraph.store import get_store


class LangGraphAgent:
    """Owns the compiled Murshid graph and thread invocation."""

    def __init__(self) -> None:
        self._graph: CompiledStateGraph | None = None

    @property
    def graph(self) -> CompiledStateGraph:
        if self._graph is None:
            self._graph = build_agent_graph(
                checkpointer=get_checkpointer(),
                store=get_store(),
            )
        return self._graph

    def thread_config(
        self,
        thread_id: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        config: dict[str, Any] = {"configurable": {"thread_id": thread_id}}
        if metadata:
            config["metadata"] = metadata
        return config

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
        return self.invoke_agent(
            question=question,
            messages=messages,
            thread_id=thread_id,
            context=context,
        )

    def invoke_agent(
        self,
        *,
        question: str,
        messages: list[AnyMessage],
        thread_id: str,
        context: RagRuntimeContext,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self.graph.invoke(
            {
                "question": question,
                "messages": messages,
                "citations": [],
                "tool_trace": [],
                "observations": [],
                "step_count": 0,
                "step_limit_reached": False,
                "pending_tool": None,
                "refused": False,
                "route": "agent",
                "retrieval_trace": None,
            },
            self.thread_config(thread_id, metadata),
            context=context,
        )

    def resume_agent(
        self,
        *,
        thread_id: str,
        resume: dict[str, Any],
        context: RagRuntimeContext,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self.graph.invoke(
            Command(resume=resume),
            self.thread_config(thread_id, metadata),
            context=context,
        )


langgraph_agent = LangGraphAgent()
