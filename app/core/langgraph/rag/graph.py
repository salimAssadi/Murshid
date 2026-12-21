"""Compile the workspace RAG graph onto the Agent Runtime checkpointer."""

from __future__ import annotations

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.core.langgraph.checkpoint import get_checkpointer
from app.core.langgraph.context import RagRuntimeContext
from app.core.langgraph.rag.nodes import decide, generate, refuse, retrieve, rewrite
from app.core.langgraph.rag.state import RagState


def build_rag_graph(
    *,
    checkpointer: BaseCheckpointSaver | None = None,
) -> CompiledStateGraph:
    """Build rewrite → retrieve → decide → generate|refuse with thread checkpoints."""
    graph = StateGraph(RagState, context_schema=RagRuntimeContext)
    graph.add_node("rewrite", rewrite)
    graph.add_node("retrieve", retrieve)
    graph.add_node("generate", generate)
    graph.add_node("refuse", refuse)
    graph.add_edge(START, "rewrite")
    graph.add_edge("rewrite", "retrieve")
    graph.add_conditional_edges(
        "retrieve",
        decide,
        {"generate": "generate", "refuse": "refuse"},
    )
    graph.add_edge("generate", END)
    graph.add_edge("refuse", END)
    return graph.compile(checkpointer=checkpointer or get_checkpointer())
