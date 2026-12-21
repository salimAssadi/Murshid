"""Workspace RAG graph: retrieve evidence, then generate a cited answer."""

from typing import Any


def __getattr__(name: str) -> Any:
    if name == "build_rag_graph":
        from app.core.langgraph.rag.graph import build_rag_graph

        return build_rag_graph
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["build_rag_graph"]
