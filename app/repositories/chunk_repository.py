"""Vector retrieval over document chunks (workspace-scoped)."""

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, joinedload

from app.models.document import Document, DocumentChunk
from app.models.enums import DocumentStatus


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

    def similarity_search(
        self,
        *,
        workspace_id: int,
        query_embedding: list[float],
        top_k: int,
    ) -> list[DocumentChunk]:
        distance = DocumentChunk.embedding.cosine_distance(query_embedding)
        stmt: Select[tuple[DocumentChunk]] = (
            select(DocumentChunk)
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
        return list(self.db.scalars(stmt).unique().all())
