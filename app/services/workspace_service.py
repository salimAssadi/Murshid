"""Workspace and membership use-cases."""

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.enums import WorkspaceRole, role_at_least
from app.models.user import User
from app.models.workspace import Workspace
from app.models.workspace_member import WorkspaceMember
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.workspace import (
    MemberAddRequest,
    MemberResponse,
    MemberUpdateRequest,
    WorkspaceCreateRequest,
    WorkspaceResponse,
)


class WorkspaceService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.workspaces = WorkspaceRepository(db)
        self.users = UserRepository(db)

    def create_workspace(self, owner: User, payload: WorkspaceCreateRequest) -> WorkspaceResponse:
        workspace = self.workspaces.create(name=payload.name.strip(), owner_id=owner.id)
        self.workspaces.add_member(
            workspace_id=workspace.id,
            user_id=owner.id,
            role=WorkspaceRole.ADMIN,
        )
        self.db.commit()
        self.db.refresh(workspace)
        return WorkspaceResponse.model_validate(workspace)

    def list_workspaces(self, user: User) -> list[WorkspaceResponse]:
        rows = self.workspaces.list_for_user(user.id)
        return [WorkspaceResponse.model_validate(row) for row in rows]

    def get_workspace(self, user: User, workspace_id: int) -> WorkspaceResponse:
        workspace, _membership = self._require_membership(user, workspace_id)
        return WorkspaceResponse.model_validate(workspace)

    def list_members(self, user: User, workspace_id: int) -> list[MemberResponse]:
        self._require_membership(user, workspace_id)
        members = self.workspaces.list_members(workspace_id)
        return [self._member_response(member) for member in members]

    def add_member(
        self,
        actor: User,
        workspace_id: int,
        payload: MemberAddRequest,
    ) -> MemberResponse:
        _workspace, actor_membership = self._require_membership(
            actor,
            workspace_id,
            minimum_role=WorkspaceRole.ADMIN,
        )
        _ = actor_membership

        target = self.users.get_by_email(payload.email)
        if target is None:
            raise NotFoundError("User with this email was not found")

        existing = self.workspaces.get_membership(workspace_id, target.id)
        if existing is not None:
            raise ConflictError("User is already a member of this workspace")

        self.workspaces.add_member(
            workspace_id=workspace_id,
            user_id=target.id,
            role=payload.role,
        )
        self.db.commit()
        members = self.workspaces.list_members(workspace_id)
        created = next(m for m in members if m.user_id == target.id)
        return self._member_response(created)

    def update_member_role(
        self,
        actor: User,
        workspace_id: int,
        target_user_id: int,
        payload: MemberUpdateRequest,
    ) -> MemberResponse:
        workspace, _actor_membership = self._require_membership(
            actor,
            workspace_id,
            minimum_role=WorkspaceRole.ADMIN,
        )

        member = self.workspaces.get_membership(workspace_id, target_user_id)
        if member is None:
            raise NotFoundError("Membership not found")

        if target_user_id == workspace.owner_id and payload.role != WorkspaceRole.ADMIN:
            raise ForbiddenError("Workspace owner must remain an admin")

        self.workspaces.update_member_role(member, payload.role)
        self.db.commit()
        members = self.workspaces.list_members(workspace_id)
        updated = next(m for m in members if m.user_id == target_user_id)
        return self._member_response(updated)

    def remove_member(self, actor: User, workspace_id: int, target_user_id: int) -> None:
        workspace, _actor_membership = self._require_membership(
            actor,
            workspace_id,
            minimum_role=WorkspaceRole.ADMIN,
        )

        if target_user_id == workspace.owner_id:
            raise ForbiddenError("Cannot remove the workspace owner")

        member = self.workspaces.get_membership(workspace_id, target_user_id)
        if member is None:
            raise NotFoundError("Membership not found")

        self.workspaces.remove_member(member)
        self.db.commit()

    def _require_membership(
        self,
        user: User,
        workspace_id: int,
        *,
        minimum_role: WorkspaceRole = WorkspaceRole.MEMBER,
    ) -> tuple[Workspace, WorkspaceMember]:
        workspace = self.workspaces.get_by_id(workspace_id)
        if workspace is None:
            raise NotFoundError("Workspace not found")

        membership = self.workspaces.get_membership(workspace_id, user.id)
        if membership is None:
            raise ForbiddenError("You are not a member of this workspace")

        if not role_at_least(membership.role, minimum_role):
            raise ForbiddenError("Insufficient workspace permissions")

        return workspace, membership

    @staticmethod
    def _member_response(member: WorkspaceMember) -> MemberResponse:
        return MemberResponse(
            id=member.id,
            workspace_id=member.workspace_id,
            user_id=member.user_id,
            role=member.role,
            created_at=member.created_at,
            email=member.user.email if member.user else None,
            full_name=member.user.full_name if member.user else None,
        )
