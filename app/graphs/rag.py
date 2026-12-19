"""RAG workflow: retrieve workspace evidence, then generate a cited answer."""

from __future__ import annotations

from typing import Any, TypedDict

from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.repositories.chunk_repository import ChunkRepository
from app.schemas.chat import CitationResponse
from app.services.llm_client import CompletionResult, LLMClient

RAG_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are Murshid, an enterprise knowledge assistant. "
            "Answer ONLY using the provided sources. "
            "Cite sources with [n] markers. "
            "If the sources are insufficient, say you don't have enough information "
            "in the current documents.",
        ),
        (
            "human",
            "Sources:\n{context}\n\n"
            "Question: {question}\n\n"
            "Answer in the same language as the question when possible.",
        ),
    ]
)


class RagState(TypedDict, total=False):
    question: str
    citations: list[CitationResponse]
    context: str
    completion: CompletionResult


def build_rag_graph(
    *,
    llm: LLMClient,
    chunks: ChunkRepository,
    workspace_id: int,
    top_k: int,
) -> CompiledStateGraph:
    def retrieve(state: RagState) -> dict[str, Any]:
        question = state["question"]
        query_embedding = llm.embed_texts([question])[0]
        retrieved_chunks = chunks.similarity_search(
            workspace_id=workspace_id,
            query_embedding=query_embedding,
            top_k=top_k,
        )
        citations = [
            CitationResponse(
                chunk_id=chunk.id,
                document_id=chunk.document_id,
                filename=chunk.document.filename if chunk.document else "unknown",
                page_number=chunk.page_number,
                snippet=chunk.content[:280],
            )
            for chunk in retrieved_chunks
        ]
        context_blocks: list[str] = []
        for index, chunk in enumerate(retrieved_chunks, start=1):
            filename = chunk.document.filename if chunk.document else "unknown"
            page = f", page {chunk.page_number}" if chunk.page_number else ""
            context_blocks.append(f"[{index}] ({filename}{page})\n{chunk.content}")
        context = "\n\n".join(context_blocks) if context_blocks else "No sources found."
        return {"citations": citations, "context": context}

    def generate(state: RagState) -> dict[str, Any]:
        prompt_messages = RAG_PROMPT.format_messages(
            context=state.get("context") or "No sources found.",
            question=state["question"],
        )
        completion = llm.complete(messages=prompt_messages)
        return {"completion": completion}

    graph = StateGraph(RagState)
    graph.add_node("retrieve", retrieve)
    graph.add_node("generate", generate)
    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "generate")
    graph.add_edge("generate", END)
    return graph.compile()
