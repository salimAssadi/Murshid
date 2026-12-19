"""Workspace RAG graph: retrieve evidence, then generate a cited answer."""

from app.core.langgraph.rag.graph import build_rag_graph

__all__ = ["build_rag_graph"]
