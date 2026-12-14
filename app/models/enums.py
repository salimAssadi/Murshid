"""Shared enumerations for domain roles."""

from enum import StrEnum


class WorkspaceRole(StrEnum):
    ADMIN = "admin"
    MANAGER = "manager"
    MEMBER = "member"


# Higher number = more privilege
ROLE_RANK: dict[WorkspaceRole, int] = {
    WorkspaceRole.MEMBER: 1,
    WorkspaceRole.MANAGER: 2,
    WorkspaceRole.ADMIN: 3,
}


def role_at_least(actual: WorkspaceRole, required: WorkspaceRole) -> bool:
    return ROLE_RANK[actual] >= ROLE_RANK[required]
