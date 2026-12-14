"""Embed document chunks after ingestion."""

from sqlalchemy.orm import Session

from app.repositories.chunk_repository import ChunkRepository
from app.services.llm_client import LLMClient
from app.services.llm_config_service import LlmConfigService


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
        self.db.flush()
        return len(pairs)
