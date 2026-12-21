"""Compile the conversational agent graph: model ↔ authorized tools."""

from __future__ import annotations

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.store.base import BaseStore

from app.core.langgraph.agent.nodes import after_model, agent_model, agent_tools
from app.core.langgraph.agent.state import AgentState
from app.core.langgraph.checkpoint import get_checkpointer
from app.core.langgraph.context import RagRuntimeContext
from app.core.langgraph.store import get_store


def build_agent_graph(
    *,
    checkpointer: BaseCheckpointSaver | None = None,
    store: BaseStore | None = None,
) -> CompiledStateGraph:
    """Build a bounded tool-calling loop for every conversation turn."""
    graph = StateGraph(AgentState, context_schema=RagRuntimeContext)
    graph.add_node("agent_model", agent_model)
    graph.add_node("agent_tools", agent_tools)
    graph.add_edge(START, "agent_model")
    graph.add_conditional_edges(
        "agent_model",
        after_model,
        {"agent_tools": "agent_tools", "__end__": END},
    )
    graph.add_edge("agent_tools", "agent_model")
    return graph.compile(
        checkpointer=checkpointer or get_checkpointer(),
        store=store or get_store(),
    )
