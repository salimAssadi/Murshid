"""Document and chunk persistence."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentChunk
from app.models.enums import DocumentStatus


class DocumentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        *,
        workspace_id: int,
        uploaded_by: int,
        filename: str,
        content_type: str,
        size_bytes: int,
        storage_path: str,
        status: DocumentStatus = DocumentStatus.QUEUED,
    ) -> Document:
        document = Document(
            workspace_id=workspace_id,
            uploaded_by=uploaded_by,
            filename=filename,
            content_type=content_type,
            size_bytes=size_bytes,
            storage_path=storage_path,
            status=status,
        )
        self.db.add(document)
        self.db.flush()
        return document

    def get_by_id(self, document_id: int) -> Document | None:
        return self.db.get(Document, document_id)

    def get_in_workspace(self, workspace_id: int, document_id: int) -> Document | None:
        stmt = select(Document).where(
            Document.id == document_id,
            Document.workspace_id == workspace_id,
        )
        return self.db.scalar(stmt)

    def list_for_workspace(self, workspace_id: int) -> list[Document]:
        stmt = (
            select(Document)
            .where(Document.workspace_id == workspace_id)
            .order_by(Document.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def mark_status(
        self,
        document: Document,
        status: DocumentStatus,
        *,
        error_message: str | None = None,
    ) -> Document:
        document.status = status
        document.error_message = error_message
        self.db.flush()
        return document

    def replace_chunks(
        self,
        *,
        document_id: int,
        workspace_id: int,
        chunks: list[dict],
    ) -> list[DocumentChunk]:
        existing = self.db.scalars(
            select(DocumentChunk).where(DocumentChunk.document_id == document_id)
        ).all()
        for row in existing:
            self.db.delete(row)
        self.db.flush()

        created: list[DocumentChunk] = []
        for item in chunks:
            chunk = DocumentChunk(
                document_id=document_id,
                workspace_id=workspace_id,
                chunk_index=item["chunk_index"],
                content=item["content"],
                token_count=item.get("token_count"),
                page_number=item.get("page_number"),
            )
            self.db.add(chunk)
            created.append(chunk)
        self.db.flush()
        return created

    def count_chunks(self, document_id: int) -> int:
        stmt = select(DocumentChunk.id).where(DocumentChunk.document_id == document_id)
        return len(list(self.db.scalars(stmt).all()))

    def delete(self, document: Document) -> None:
        self.db.delete(document)
        self.db.flush()
