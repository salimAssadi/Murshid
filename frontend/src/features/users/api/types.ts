import type { WorkspaceMember } from '@/types/murshid';

export const WORKSPACE_ROLES = ['admin', 'manager', 'member'] as const;

export type WorkspaceRole = (typeof WORKSPACE_ROLES)[number];

export type User = {
  id: number;
  membership_id: number;
  workspace_id: number;
  full_name: string;
  email: string;
  role: WorkspaceRole;
  created_at: string;
};

export type UserFilters = {
  page?: number;
  limit?: number;
  roles?: string;
  search?: string;
  sort?: string;
};

export type UsersResponse = {
  success: boolean;
  total_users: number;
  offset: number;
  limit: number;
  users: User[];
};

export type AddMemberPayload = {
  email: string;
  role: WorkspaceRole;
};

export type UpdateMemberPayload = {
  role: WorkspaceRole;
};

export function isWorkspaceRole(value: string): value is WorkspaceRole {
  return WORKSPACE_ROLES.includes(value as WorkspaceRole);
}

export function toWorkspaceUser(member: WorkspaceMember): User {
  return {
    id: member.user_id,
    membership_id: member.id,
    workspace_id: member.workspace_id,
    full_name: member.full_name?.trim() || member.email || `User ${member.user_id}`,
    email: member.email ?? '',
    role: member.role,
    created_at: member.created_at
  };
}
