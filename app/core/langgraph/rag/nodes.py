"""RAG graph nodes.

Nodes read conversation state and take live collaborators from
``Runtime[RagRuntimeContext]``. Authorization stays in the service layer
before the graph runs.
"""

from __future__ import annotations

from typing import Any

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.runtime import Runtime

from app.core.langgraph.context import RagRuntimeContext
from app.core.langgraph.rag.state import RagState
from app.core.prompts.rag import RAG_TURN_PROMPT, SHORT_TERM_MEMORY_WINDOW
from app.schemas.chat import CitationResponse


def retrieve(state: RagState, runtime: Runtime[RagRuntimeContext]) -> dict[str, Any]:
    """Search workspace chunks using a memory-aware retrieval query."""
    context = runtime.context
    question = state["question"]
    retrieval_query = _retrieval_query(question, state.get("messages") or [])
    query_embedding = context.llm.embed_texts([retrieval_query])[0]
    retrieved_chunks = context.chunks.similarity_search(
        workspace_id=context.workspace_id,
        query_embedding=query_embedding,
        top_k=context.top_k,
    )
    citations = [
        CitationResponse(
            chunk_id=chunk.id,
            document_id=chunk.document_id,
            filename=chunk.document.filename if chunk.document else "unknown",
            page_number=chunk.page_number,
            snippet=chunk.content[:280],
        ).model_dump()
        for chunk in retrieved_chunks
    ]
    context_blocks: list[str] = []
    for index, chunk in enumerate(retrieved_chunks, start=1):
        filename = chunk.document.filename if chunk.document else "unknown"
        page = f", page {chunk.page_number}" if chunk.page_number else ""
        context_blocks.append(f"[{index}] ({filename}{page})\n{chunk.content}")
    packed_context = "\n\n".join(context_blocks) if context_blocks else "No sources found."
    return {
        "citations": citations,
        "context": packed_context,
        "retrieval_query": retrieval_query,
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
    return {
        "completion": completion,
        "messages": [AIMessage(content=completion["content"])],
    }


def _retrieval_query(question: str, messages: list[AnyMessage]) -> str:
    """Anchor follow-up questions to the previous user turn."""
    previous_user = _previous_user_text(messages, current_question=question)
    if not previous_user:
        return question
    return f"{previous_user}\n{question}"


def _previous_user_text(messages: list[AnyMessage], *, current_question: str) -> str:
    user_texts = [
        str(message.content)
        for message in messages
        if isinstance(message, HumanMessage) and str(message.content).strip()
    ]
    if user_texts and user_texts[-1] == current_question:
        user_texts = user_texts[:-1]
    return user_texts[-1] if user_texts else ""


def _memory_window(messages: list[AnyMessage]) -> list[AnyMessage]:
    """Keep prior turns only. The current question is sent in the RAG turn prompt."""
    prior = list(messages)
    if prior and isinstance(prior[-1], HumanMessage):
        prior = prior[:-1]
    if len(prior) <= SHORT_TERM_MEMORY_WINDOW:
        return prior
    return prior[-SHORT_TERM_MEMORY_WINDOW:]
