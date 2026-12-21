"""RAG graph nodes.

Nodes read conversation state and take live collaborators from
``Runtime[RagRuntimeContext]``. Authorization stays in the service layer
before the graph runs.
"""

from __future__ import annotations

from typing import Any, Literal

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.runtime import Runtime

from app.core.langgraph.context import RagRuntimeContext
from app.core.langgraph.rag.state import RagState
from app.core.prompts.rag import RAG_TURN_PROMPT, SHORT_TERM_MEMORY_WINDOW
from app.schemas.chat import CitationResponse
from app.services.knowledge_plane import REFUSAL_MESSAGE, rewrite_query


def rewrite(state: RagState, runtime: Runtime[RagRuntimeContext]) -> dict[str, Any]:
    """Turn a follow-up into a standalone retrieval query."""
    rewritten = rewrite_query(
        state["question"],
        state.get("messages") or [],
        runtime.context.llm,
    )
    return {
        "retrieval_query": rewritten,
        "rewritten_query": rewritten,
    }


def retrieve(state: RagState, runtime: Runtime[RagRuntimeContext]) -> dict[str, Any]:
    """Run the Knowledge Plane and pack evidence or an empty refusal context."""
    context = runtime.context
    result = context.knowledge.retrieve(
        workspace_id=context.workspace_id,
        question=state["question"],
        messages=state.get("messages") or [],
        top_k=context.top_k,
        llm=context.llm,
    )
    citations = [
        CitationResponse(
            chunk_id=item.chunk_id,
            document_id=item.document_id,
            filename=item.filename,
            page_number=item.page_number,
            snippet=item.snippet,
            score=item.rerank_score,
            dense_score=item.dense_score,
            sparse_score=item.sparse_score,
        ).model_dump()
        for item in result.evidence
    ]
    context_blocks: list[str] = []
    for index, item in enumerate(result.evidence, start=1):
        page = f", page {item.page_number}" if item.page_number else ""
        context_blocks.append(f"[{index}] ({item.filename}{page})\n{item.content}")
    packed_context = "\n\n".join(context_blocks) if context_blocks else "No sources found."
    return {
        "citations": citations,
        "context": packed_context,
        "retrieval_query": result.rewritten_query,
        "rewritten_query": result.rewritten_query,
        "retrieval_trace": result.trace(),
        "refused": result.refused,
        "decision": result.decision,
    }


def decide(state: RagState) -> Literal["generate", "refuse"]:
    """Send weak evidence to the refusal node instead of the generator."""
    if state.get("refused") or state.get("decision") == "refuse":
        return "refuse"
    return "generate"


def refuse(state: RagState) -> dict[str, Any]:
    """Return a deterministic refusal without asking the model to improvise."""
    return {
        "citations": [],
        "refused": True,
        "decision": "refuse",
        "completion": {
            "content": REFUSAL_MESSAGE,
            "model": "knowledge-plane",
            "latency_ms": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        },
        "messages": [AIMessage(content=REFUSAL_MESSAGE)],
    }


def generate(state: RagState, runtime: Runtime[RagRuntimeContext]) -> dict[str, Any]:
    """Generate a cited answer using sources plus a short-term memory window."""
    history = _memory_window(state.get("messages") or [])
    turn_messages = RAG_TURN_PROMPT.format_messages(
        context=state.get("context") or "No sources found.",
        question=state["question"],
    )
    prompt_messages = [turn_messages[0], *history, turn_messages[1]]
    completion = runtime.context.llm.complete(messages=prompt_messages)
    cited = _citations_used_in_answer(completion["content"], state.get("citations") or [])
    return {
        "completion": completion,
        "citations": cited,
        "refused": False,
        "decision": "generate",
        "messages": [AIMessage(content=completion["content"])],
    }


def _citations_used_in_answer(
    answer: str,
    citations: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    used: list[dict[str, Any]] = []
    for index, citation in enumerate(citations, start=1):
        if f"[{index}]" in answer:
            used.append(citation)
    return used or citations


def _memory_window(messages: list[AnyMessage]) -> list[AnyMessage]:
    """Keep prior turns only. The current question is sent in the RAG turn prompt."""
    prior = list(messages)
    if prior and isinstance(prior[-1], HumanMessage):
        prior = prior[:-1]
    if len(prior) <= SHORT_TERM_MEMORY_WINDOW:
        return prior
    return prior[-SHORT_TERM_MEMORY_WINDOW:]
