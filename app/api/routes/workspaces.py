"""Workspace and membership endpoints."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.workspace import (
    MemberAddRequest,
    MemberResponse,
    MemberUpdateRequest,
    WorkspaceCreateRequest,
    WorkspaceResponse,
)
from app.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
def create_workspace(
    payload: WorkspaceCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkspaceResponse:
    return WorkspaceService(db).create_workspace(current_user, payload)


@router.get("", response_model=list[WorkspaceResponse])
def list_workspaces(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[WorkspaceResponse]:
    return WorkspaceService(db).list_workspaces(current_user)


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
def get_workspace(
    workspace_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkspaceResponse:
    return WorkspaceService(db).get_workspace(current_user, workspace_id)


@router.get("/{workspace_id}/members", response_model=list[MemberResponse])
def list_members(
    workspace_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MemberResponse]:
    return WorkspaceService(db).list_members(current_user, workspace_id)


@router.post(
    "/{workspace_id}/members",
    response_model=MemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    workspace_id: int,
    payload: MemberAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MemberResponse:
    return WorkspaceService(db).add_member(current_user, workspace_id, payload)


@router.patch("/{workspace_id}/members/{user_id}", response_model=MemberResponse)
def update_member(
    workspace_id: int,
    user_id: int,
    payload: MemberUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MemberResponse:
    return WorkspaceService(db).update_member_role(
        current_user,
        workspace_id,
        user_id,
        payload,
    )


@router.delete("/{workspace_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    workspace_id: int,
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    WorkspaceService(db).remove_member(current_user, workspace_id, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
