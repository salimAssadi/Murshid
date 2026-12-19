"""Document ingestion endpoints (Phase 2)."""

from fastapi import APIRouter, Depends, File, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.exceptions import ValidationAppError
from app.models.user import User
from app.schemas.document import DocumentListResponse, DocumentResponse
from app.services.document_service import DocumentService

router = APIRouter(prefix="/workspaces/{workspace_id}/documents", tags=["documents"])


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    workspace_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    if not file.filename:
        raise ValidationAppError("Filename is required")
    data = await file.read()
    return DocumentService(db).upload(
        current_user,
        workspace_id,
        filename=file.filename,
        data=data,
        content_type=file.content_type,
    )


@router.get("", response_model=DocumentListResponse)
def list_documents(
    workspace_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    items = DocumentService(db).list_documents(current_user, workspace_id)
    return DocumentListResponse(items=items)


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    workspace_id: int,
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    return DocumentService(db).get_document(current_user, workspace_id, document_id)


@router.post("/{document_id}/reprocess", response_model=DocumentResponse)
def reprocess_document(
    workspace_id: int,
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    return DocumentService(db).reprocess(current_user, workspace_id, document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    workspace_id: int,
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    DocumentService(db).delete(current_user, workspace_id, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
