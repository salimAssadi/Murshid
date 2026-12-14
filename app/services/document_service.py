"""Document ingestion use-cases (Phase 2)."""

from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationAppError
from app.models.document import Document
from app.models.enums import DocumentStatus, WorkspaceRole, role_at_least
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.document import DocumentResponse
from app.services.chunking_service import ChunkingService
from app.services.embedding_service import EmbeddingService
from app.services.extraction_service import ExtractionService
from app.services.storage_service import StorageService

ALLOWED_EXTENSIONS = {".txt", ".md", ".pdf"}
CONTENT_TYPE_BY_EXT = {
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".pdf": "application/pdf",
}


class DocumentService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.documents = DocumentRepository(db)
        self.workspaces = WorkspaceRepository(db)
        self.storage = StorageService()
        self.extraction = ExtractionService()
        self.chunking = ChunkingService()
        self.settings = get_settings()

    def upload(
        self,
        actor: User,
        workspace_id: int,
        *,
        filename: str,
        data: bytes,
        content_type: str | None,
    ) -> DocumentResponse:
        self._require_membership(actor, workspace_id)

        extension = Path(filename).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise ValidationAppError(
                f"Unsupported file type '{extension}'. Allowed: .txt, .md, .pdf"
            )
        if not data:
            raise ValidationAppError("Uploaded file is empty")
        if len(data) > self.settings.max_upload_bytes:
            raise ValidationAppError(
                f"File exceeds max size of {self.settings.max_upload_bytes} bytes"
            )

        resolved_type = content_type or CONTENT_TYPE_BY_EXT.get(extension, "application/octet-stream")
        storage_path = self.storage.save(
            workspace_id=workspace_id,
            filename=filename,
            data=data,
        )

        document = self.documents.create(
            workspace_id=workspace_id,
            uploaded_by=actor.id,
            filename=Path(filename).name,
            content_type=resolved_type,
            size_bytes=len(data),
            storage_path=storage_path,
            status=DocumentStatus.QUEUED,
        )
        self.db.commit()
        self.db.refresh(document)

        return self._process_document(document)

    def list_documents(self, actor: User, workspace_id: int) -> list[DocumentResponse]:
        self._require_membership(actor, workspace_id)
        rows = self.documents.list_for_workspace(workspace_id)
        return [self._to_response(row) for row in rows]

    def get_document(
        self,
        actor: User,
        workspace_id: int,
        document_id: int,
    ) -> DocumentResponse:
        self._require_membership(actor, workspace_id)
        document = self.documents.get_in_workspace(workspace_id, document_id)
        if document is None:
            raise NotFoundError("Document not found")
        return self._to_response(document)

    def reprocess(
        self,
        actor: User,
        workspace_id: int,
        document_id: int,
    ) -> DocumentResponse:
        membership = self._require_membership(
            actor,
            workspace_id,
            minimum_role=WorkspaceRole.MANAGER,
        )
        _ = membership
        document = self.documents.get_in_workspace(workspace_id, document_id)
        if document is None:
            raise NotFoundError("Document not found")
        return self._process_document(document)

    def delete(
        self,
        actor: User,
        workspace_id: int,
        document_id: int,
    ) -> None:
        membership = self._require_membership(actor, workspace_id)
        document = self.documents.get_in_workspace(workspace_id, document_id)
        if document is None:
            raise NotFoundError("Document not found")

        is_admin = role_at_least(membership.role, WorkspaceRole.ADMIN)
        is_uploader = document.uploaded_by == actor.id
        if not (is_admin or is_uploader):
            raise ForbiddenError("Only the uploader or a workspace admin can delete this document")

        storage_path = document.storage_path
        self.documents.delete(document)
        self.db.commit()
        self.storage.delete(storage_path)

    def _process_document(self, document: Document) -> DocumentResponse:
        self.documents.mark_status(document, DocumentStatus.PROCESSING, error_message=None)
        self.db.commit()

        try:
            text, page_markers = self.extraction.extract(
                storage_path=document.storage_path,
                filename=document.filename,
            )
            if not text.strip():
                raise ValidationAppError("No extractable text found in document")

            chunks = self.chunking.chunk_text(text, page_markers=page_markers)
            if not chunks:
                raise ValidationAppError("Chunking produced no content")

            self.documents.replace_chunks(
                document_id=document.id,
                workspace_id=document.workspace_id,
                chunks=chunks,
            )
            # Phase 3: embed chunks so RAG can retrieve them
            EmbeddingService(self.db).embed_document_chunks(
                document.id,
                workspace_id=document.workspace_id,
            )
            self.documents.mark_status(document, DocumentStatus.READY, error_message=None)
            self.db.commit()
            self.db.refresh(document)
            return self._to_response(document)
        except Exception as exc:
            message = str(exc)
            self.db.rollback()
            # Re-load document after rollback
            document = self.documents.get_by_id(document.id)
            if document is None:
                raise
            self.documents.mark_status(
                document,
                DocumentStatus.FAILED,
                error_message=message[:1000],
            )
            self.db.commit()
            self.db.refresh(document)
            if isinstance(exc, ValidationAppError):
                return self._to_response(document)
            return self._to_response(document)

    def _require_membership(
        self,
        user: User,
        workspace_id: int,
        *,
        minimum_role: WorkspaceRole = WorkspaceRole.MEMBER,
    ):
        workspace = self.workspaces.get_by_id(workspace_id)
        if workspace is None:
            raise NotFoundError("Workspace not found")
        membership = self.workspaces.get_membership(workspace_id, user.id)
        if membership is None:
            raise ForbiddenError("You are not a member of this workspace")
        if not role_at_least(membership.role, minimum_role):
            raise ForbiddenError("Insufficient workspace permissions")
        return membership

    def _to_response(self, document: Document) -> DocumentResponse:
        return DocumentResponse(
            id=document.id,
            workspace_id=document.workspace_id,
            uploaded_by=document.uploaded_by,
            filename=document.filename,
            content_type=document.content_type,
            size_bytes=document.size_bytes,
            status=document.status,
            error_message=document.error_message,
            chunk_count=self.documents.count_chunks(document.id),
            created_at=document.created_at,
            updated_at=document.updated_at,
        )
