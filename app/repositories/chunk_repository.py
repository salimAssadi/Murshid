"""Hybrid retrieval over document chunks (workspace-scoped)."""

import re
from dataclasses import dataclass

from sqlalchemy import Select, func, select, text
from sqlalchemy.orm import Session, joinedload

from app.models.document import Document, DocumentChunk
from app.models.enums import DocumentStatus

_TOKEN_RE = re.compile(r"[a-z0-9\u0600-\u06ff]+", re.IGNORECASE)
_SPARSE_STOPWORDS = {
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
}


@dataclass(frozen=True, slots=True)
class ScoredChunk:
    chunk: DocumentChunk
    score: float


class ChunkRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_document(self, document_id: int) -> list[DocumentChunk]:
        stmt = (
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index.asc())
        )
        return list(self.db.scalars(stmt).all())

    def update_embeddings(self, pairs: list[tuple[int, list[float]]]) -> None:
        for chunk_id, vector in pairs:
            chunk = self.db.get(DocumentChunk, chunk_id)
            if chunk is not None:
                chunk.embedding = vector
        self.db.flush()

    def refresh_search_vectors(self, document_id: int) -> None:
        self.db.execute(
            text(
                "UPDATE document_chunks "
                "SET search_vector = to_tsvector('simple', content) "
                "WHERE document_id = :document_id"
            ),
            {"document_id": document_id},
        )
        self.db.flush()

    def get_in_workspace(
        self,
        *,
        workspace_id: int,
        chunk_id: int,
    ) -> DocumentChunk | None:
        loaded = self.get_many_in_workspace(
            workspace_id=workspace_id,
            chunk_ids=[chunk_id],
        )
        return loaded.get(chunk_id)

    def get_many_in_workspace(
        self,
        *,
        workspace_id: int,
        chunk_ids: list[int],
    ) -> dict[int, DocumentChunk]:
        if not chunk_ids:
            return {}
        stmt = (
            select(DocumentChunk)
            .join(Document, Document.id == DocumentChunk.document_id)
            .options(joinedload(DocumentChunk.document))
            .where(
                DocumentChunk.workspace_id == workspace_id,
                Document.status == DocumentStatus.READY,
                DocumentChunk.id.in_(chunk_ids),
            )
        )
        rows = list(self.db.scalars(stmt).unique().all())
        return {row.id: row for row in rows}

    def similarity_search(
        self,
        *,
        workspace_id: int,
        query_embedding: list[float],
        top_k: int,
    ) -> list[ScoredChunk]:
        distance = DocumentChunk.embedding.cosine_distance(query_embedding)
        stmt: Select = (
            select(DocumentChunk, distance.label("distance"))
            .join(Document, Document.id == DocumentChunk.document_id)
            .options(joinedload(DocumentChunk.document))
            .where(
                DocumentChunk.workspace_id == workspace_id,
                Document.status == DocumentStatus.READY,
                DocumentChunk.embedding.is_not(None),
            )
            .order_by(distance)
            .limit(top_k)
        )
        results: list[ScoredChunk] = []
        for chunk, distance_value in self.db.execute(stmt).unique().all():
            score = 1.0 - float(distance_value)
            results.append(ScoredChunk(chunk=chunk, score=score))
        return results

    def sparse_search(
        self,
        *,
        workspace_id: int,
        query: str,
        top_k: int,
    ) -> list[ScoredChunk]:
        tsquery_text = _sparse_or_query(query)
        if not tsquery_text:
            return []
        tsquery = func.to_tsquery("simple", tsquery_text)
        rank = func.ts_rank_cd(DocumentChunk.search_vector, tsquery)
        stmt: Select = (
            select(DocumentChunk, rank.label("rank"))
            .join(Document, Document.id == DocumentChunk.document_id)
            .options(joinedload(DocumentChunk.document))
            .where(
                DocumentChunk.workspace_id == workspace_id,
                Document.status == DocumentStatus.READY,
                DocumentChunk.search_vector.is_not(None),
                DocumentChunk.search_vector.op("@@")(tsquery),
            )
            .order_by(rank.desc())
            .limit(top_k)
        )
        results: list[ScoredChunk] = []
        for chunk, rank_value in self.db.execute(stmt).unique().all():
            results.append(ScoredChunk(chunk=chunk, score=float(rank_value or 0.0)))
        return results


def _sparse_or_query(query: str) -> str:
    tokens = [
        token
        for token in _TOKEN_RE.findall(query.lower())
        if token not in _SPARSE_STOPWORDS and len(token) > 1
    ]
    # Keep unique tokens in query order so to_tsquery stays deterministic.
    unique: list[str] = []
    seen: set[str] = set()
    for token in tokens:
        if token in seen:
            continue
        seen.add(token)
        unique.append(token)
    return " | ".join(unique)
