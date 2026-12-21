"""Workspace Knowledge Plane: rewrite, hybrid retrieve, rerank, refuse."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from langchain_core.messages import AnyMessage, HumanMessage

from app.core.config import get_settings
from app.core.langgraph.rag.fusion import reciprocal_rank_fusion, rrf_scores
from app.repositories.chunk_repository import ChunkRepository, ScoredChunk
from app.services.llm.service import LLMClient

_TOKEN_RE = re.compile(r"[a-z0-9\u0600-\u06ff]+", re.IGNORECASE)
_STOPWORDS = {
    "a",
    "an",
    "the",
    "is",
    "are",
    "was",
    "were",
    "be",
    "to",
    "of",
    "in",
    "on",
    "for",
    "and",
    "or",
    "what",
    "who",
    "whom",
    "which",
    "how",
    "do",
    "does",
    "did",
    "must",
    "can",
    "could",
    "should",
    "please",
    "me",
    "my",
    "our",
    "your",
}
_CONTEXT_PRONOUNS = {
    "them",
    "they",
    "their",
    "it",
    "its",
    "this",
    "that",
    "those",
    "these",
    "he",
    "she",
    "his",
    "her",
}
REFUSAL_MESSAGE = (
    "I don't have enough information in the current documents to answer that."
)


@dataclass(slots=True)
class RankedEvidence:
    chunk_id: int
    document_id: int
    filename: str
    page_number: int | None
    snippet: str
    content: str
    dense_score: float | None
    sparse_score: float | None
    rrf_score: float
    rerank_score: float
    lexical_overlap: float


@dataclass(slots=True)
class KnowledgeResult:
    original_query: str
    rewritten_query: str
    decision: str
    refused: bool
    evidence: list[RankedEvidence] = field(default_factory=list)
    candidates: list[dict[str, Any]] = field(default_factory=list)

    def trace(self) -> dict[str, Any]:
        return {
            "original_query": self.original_query,
            "rewritten_query": self.rewritten_query,
            "decision": self.decision,
            "candidates": self.candidates,
        }


class KnowledgePlane:
    """Deterministic retrieval plane used by the RAG graph."""

    def __init__(self, chunks: ChunkRepository) -> None:
        self.chunks = chunks
        self.settings = get_settings()

    def retrieve(
        self,
        *,
        workspace_id: int,
        question: str,
        messages: list[AnyMessage],
        top_k: int,
        llm: LLMClient,
    ) -> KnowledgeResult:
        rewritten = rewrite_query(question, messages, llm)
        candidate_k = max(top_k, self.settings.rag_candidate_k)
        query_embedding = llm.embed_texts([rewritten])[0]
        dense_hits = self.chunks.similarity_search(
            workspace_id=workspace_id,
            query_embedding=query_embedding,
            top_k=candidate_k,
        )
        sparse_hits = self.chunks.sparse_search(
            workspace_id=workspace_id,
            query=rewritten,
            top_k=candidate_k,
        )
        fused_ids = reciprocal_rank_fusion(
            dense_ids=[hit.chunk.id for hit in dense_hits],
            sparse_ids=[hit.chunk.id for hit in sparse_hits],
            k=self.settings.rag_rrf_k,
        )
        fused_scores = rrf_scores(
            dense_ids=[hit.chunk.id for hit in dense_hits],
            sparse_ids=[hit.chunk.id for hit in sparse_hits],
            k=self.settings.rag_rrf_k,
        )
        dense_by_id = {hit.chunk.id: hit for hit in dense_hits}
        sparse_by_id = {hit.chunk.id: hit for hit in sparse_hits}
        loaded = self.chunks.get_many_in_workspace(
            workspace_id=workspace_id,
            chunk_ids=fused_ids,
        )

        ranked: list[RankedEvidence] = []
        for chunk_id in fused_ids:
            chunk = loaded.get(chunk_id)
            if chunk is None:
                continue
            overlap = lexical_overlap(rewritten, chunk.content)
            rrf_score = fused_scores.get(chunk_id, 0.0)
            dense_score = _score_of(dense_by_id.get(chunk_id)) or 0.0
            if llm.config.mock_mode:
                rerank_score = (0.55 * overlap) + (0.45 * _normalize_rrf(rrf_score))
            else:
                rerank_score = (
                    (0.60 * max(0.0, dense_score))
                    + (0.25 * _normalize_rrf(rrf_score))
                    + (0.15 * overlap)
                )
            filename = chunk.document.filename if chunk.document else "unknown"
            ranked.append(
                RankedEvidence(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    filename=filename,
                    page_number=chunk.page_number,
                    snippet=chunk.content[:280],
                    content=chunk.content,
                    dense_score=_score_of(dense_by_id.get(chunk_id)),
                    sparse_score=_score_of(sparse_by_id.get(chunk_id)),
                    rrf_score=rrf_score,
                    rerank_score=rerank_score,
                    lexical_overlap=overlap,
                )
            )

        ranked.sort(key=lambda item: (-item.rerank_score, item.chunk_id))
        selected = ranked[:top_k]
        refused = _should_refuse(
            selected,
            self.settings.rag_min_evidence_score,
            mock_mode=llm.config.mock_mode,
            min_dense_score=self.settings.rag_min_dense_score,
        )
        decision = "refuse" if refused else "generate"
        evidence = [] if refused else selected
        candidates = [_candidate_payload(item) for item in ranked]
        return KnowledgeResult(
            original_query=question,
            rewritten_query=rewritten,
            decision=decision,
            refused=refused,
            evidence=evidence,
            candidates=candidates,
        )


def rewrite_query(
    question: str,
    messages: list[AnyMessage],
    llm: LLMClient,
) -> str:
    previous = _previous_user_text(messages, current_question=question)
    stripped = question.strip()
    if not previous:
        return stripped
    if llm.config.mock_mode:
        if _needs_conversation_context(stripped):
            return f"{previous}\n{stripped}".strip()
        return stripped

    completion = llm.complete(
        messages=[
            {
                "role": "system",
                "content": (
                    "Rewrite the latest user question into a standalone search query. "
                    "Keep names, numbers, and policy terms. Return only the query."
                ),
            },
            {
                "role": "user",
                "content": f"Previous question: {previous}\nLatest question: {question}",
            },
        ]
    )
    rewritten = completion["content"].strip()
    return rewritten or f"{previous}\n{question}".strip()


def lexical_overlap(query: str, content: str) -> float:
    query_tokens = _content_tokens(query)
    content_tokens = _content_tokens(content)
    if not query_tokens or not content_tokens:
        return 0.0
    return len(query_tokens & content_tokens) / len(query_tokens)


def _should_refuse(
    selected: list[RankedEvidence],
    min_score: float,
    *,
    mock_mode: bool,
    min_dense_score: float,
) -> bool:
    if not selected:
        return True
    best = selected[0]
    if mock_mode:
        if best.lexical_overlap <= 0:
            return True
        return best.rerank_score < min_score
    dense = best.dense_score or 0.0
    sparse = best.sparse_score or 0.0
    if dense < min_dense_score and sparse <= 0 and best.lexical_overlap <= 0:
        return True
    return best.rerank_score < min_score


def _normalize_rrf(score: float) -> float:
    # Two lists contributing 1/(k+1) is a strong hit; squash into 0..1.
    return max(0.0, min(1.0, score / 0.04))


def _score_of(hit: ScoredChunk | None) -> float | None:
    if hit is None:
        return None
    return hit.score


def _candidate_payload(item: RankedEvidence) -> dict[str, Any]:
    return {
        "chunk_id": item.chunk_id,
        "document_id": item.document_id,
        "filename": item.filename,
        "page_number": item.page_number,
        "snippet": item.snippet,
        "dense_score": item.dense_score,
        "sparse_score": item.sparse_score,
        "rrf_score": item.rrf_score,
        "rerank_score": item.rerank_score,
        "lexical_overlap": item.lexical_overlap,
    }


def _content_tokens(text: str) -> set[str]:
    return {
        token
        for token in _TOKEN_RE.findall(text.lower())
        if token not in _STOPWORDS and len(token) > 1
    }


def _needs_conversation_context(question: str) -> bool:
    tokens = set(_TOKEN_RE.findall(question.lower()))
    if tokens & _CONTEXT_PRONOUNS:
        return True
    return len(_content_tokens(question)) < 3


def _previous_user_text(messages: list[AnyMessage], *, current_question: str) -> str:
    user_texts = [
        str(message.content)
        for message in messages
        if isinstance(message, HumanMessage) and str(message.content).strip()
    ]
    if user_texts and user_texts[-1] == current_question:
        user_texts = user_texts[:-1]
    return user_texts[-1] if user_texts else ""
