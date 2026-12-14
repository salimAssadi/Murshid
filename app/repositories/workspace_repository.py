"""Workspace + membership persistence."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.enums import WorkspaceRole
from app.models.workspace import Workspace
from app.models.workspace_member import WorkspaceMember


class WorkspaceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, *, name: str, owner_id: int) -> Workspace:
        workspace = Workspace(name=name, owner_id=owner_id)
        self.db.add(workspace)
        self.db.flush()
        return workspace

    def get_by_id(self, workspace_id: int) -> Workspace | None:
        return self.db.get(Workspace, workspace_id)

    def list_for_user(self, user_id: int) -> list[Workspace]:
        stmt = (
            select(Workspace)
            .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
            .where(WorkspaceMember.user_id == user_id)
            .order_by(Workspace.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def add_member(
        self,
        *,
        workspace_id: int,
        user_id: int,
        role: WorkspaceRole,
    ) -> WorkspaceMember:
        member = WorkspaceMember(
            workspace_id=workspace_id,
            user_id=user_id,
            role=role,
        )
        self.db.add(member)
        self.db.flush()
        return member

    def get_membership(self, workspace_id: int, user_id: int) -> WorkspaceMember | None:
        stmt = select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user_id,
        )
        return self.db.scalar(stmt)

    def list_members(self, workspace_id: int) -> list[WorkspaceMember]:
        stmt = (
            select(WorkspaceMember)
            .options(joinedload(WorkspaceMember.user))
            .where(WorkspaceMember.workspace_id == workspace_id)
            .order_by(WorkspaceMember.id.asc())
        )
        return list(self.db.scalars(stmt).unique().all())

    def update_member_role(self, member: WorkspaceMember, role: WorkspaceRole) -> WorkspaceMember:
        member.role = role
        self.db.flush()
        return member

    def remove_member(self, member: WorkspaceMember) -> None:
        self.db.delete(member)
        self.db.flush()
