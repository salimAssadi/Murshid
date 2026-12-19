"""Compile the workspace RAG graph onto the Agent Runtime checkpointer."""

from __future__ import annotations

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.core.langgraph.checkpoint import get_checkpointer
from app.core.langgraph.context import RagRuntimeContext
from app.core.langgraph.rag.nodes import generate, retrieve
from app.core.langgraph.rag.state import RagState


def build_rag_graph(
    *,
    checkpointer: BaseCheckpointSaver | None = None,
) -> CompiledStateGraph:
    """Build retrieve → generate with thread checkpoints and runtime context."""
    graph = StateGraph(RagState, context_schema=RagRuntimeContext)
    graph.add_node("retrieve", retrieve)
    graph.add_node("generate", generate)
    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "generate")
    graph.add_edge("generate", END)
    return graph.compile(checkpointer=checkpointer or get_checkpointer())
