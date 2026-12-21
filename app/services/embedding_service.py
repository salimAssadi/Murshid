"""Embed document chunks after ingestion."""

from sqlalchemy.orm import Session

from app.repositories.chunk_repository import ChunkRepository
from app.services.llm.config import LlmConfigService
from app.services.llm.service import LLMClient


class EmbeddingService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.chunks = ChunkRepository(db)
        self.llm_config = LlmConfigService(db)

    def embed_document_chunks(self, document_id: int, *, workspace_id: int) -> int:
        rows = self.chunks.list_for_document(document_id)
        if not rows:
            return 0

        config = self.llm_config.resolve_for_workspace(workspace_id)
        llm = LLMClient(config)
        texts = [row.content for row in rows]
        vectors = llm.embed_texts(texts)
        pairs = [(row.id, vector) for row, vector in zip(rows, vectors, strict=True)]
        self.chunks.update_embeddings(pairs)
        self.chunks.refresh_search_vectors(document_id)
        self.db.flush()
        return len(pairs)
