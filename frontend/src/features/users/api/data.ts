import 'server-only';

import { listMembers, listWorkspaces } from '@/features/workspaces/api/data';
import { getActiveWorkspaceId } from '@/lib/auth-token';
import { ApiError } from '@/lib/api-error';
import { verifySession } from '@/lib/dal';
import { backendJson } from '@/lib/server-api';
import type { WorkspaceMember } from '@/types/murshid';
import {
  isWorkspaceRole,
  toWorkspaceUser,
  type AddMemberPayload,
  type UpdateMemberPayload,
  type User,
  type UserFilters,
  type UsersResponse
} from './types';

async function requireActiveWorkspaceId() {
  const session = await verifySession();
  if (!session) throw new ApiError('Not authenticated', 401);

  const workspaces = await listWorkspaces();
  const activeId = await getActiveWorkspaceId();
  const workspace = workspaces.find((item) => item.id === activeId) ?? workspaces[0] ?? null;
  if (!workspace) throw new ApiError('Create a workspace before managing members', 400);

  return workspace.id;
}

function parseRoles(roles: string | undefined) {
  if (!roles) return [];

  // Faceted filters serialize as `admin,manager` or with an operator prefix.
  const raw = roles.includes('.') ? roles.slice(roles.indexOf('.') + 1) : roles;
  return raw
    .split(/[.,]/)
    .map((role) => role.trim().toLowerCase())
    .filter(isWorkspaceRole);
}

function sortUsers(users: User[], sort: string | undefined) {
  if (!sort) return users;

  try {
    const sortItems = JSON.parse(sort) as { id: string; desc: boolean }[];
    const first = sortItems[0];
    if (!first) return users;

    return [...users].sort((left, right) => {
      const leftValue = first.id === 'name' ? left.full_name : left[first.id as keyof User];
      const rightValue = first.id === 'name' ? right.full_name : right[first.id as keyof User];
      const leftText = String(leftValue ?? '').toLowerCase();
      const rightText = String(rightValue ?? '').toLowerCase();
      return first.desc ? rightText.localeCompare(leftText) : leftText.localeCompare(rightText);
    });
  } catch {
    return users;
  }
}

export async function getUsers(filters: UserFilters): Promise<UsersResponse> {
  const workspaceId = await requireActiveWorkspaceId();
  const members = await listMembers(workspaceId);
  const roles = parseRoles(filters.roles);
  const search = filters.search?.trim().toLowerCase();

  let users = members.map(toWorkspaceUser);

  if (roles.length > 0) {
    users = users.filter((user) => roles.includes(user.role));
  }

  if (search) {
    users = users.filter(
      (user) =>
        user.full_name.toLowerCase().includes(search) || user.email.toLowerCase().includes(search)
    );
  }

  users = sortUsers(users, filters.sort);

  const page = Math.max(1, filters.page ?? 1);
  const limit = Math.max(1, filters.limit ?? 10);
  const offset = (page - 1) * limit;

  return {
    success: true,
    total_users: users.length,
    offset,
    limit,
    users: users.slice(offset, offset + limit)
  };
}

export async function createUser(payload: AddMemberPayload) {
  const workspaceId = await requireActiveWorkspaceId();
  const member = await backendJson<WorkspaceMember>(`/workspaces/${workspaceId}/members`, {
    method: 'POST',
    json: payload
  });
  return toWorkspaceUser(member);
}

export async function updateUser(userId: number, payload: UpdateMemberPayload) {
  const workspaceId = await requireActiveWorkspaceId();
  const member = await backendJson<WorkspaceMember>(
    `/workspaces/${workspaceId}/members/${userId}`,
    {
      method: 'PATCH',
      json: payload
    }
  );
  return toWorkspaceUser(member);
}

export async function deleteUser(userId: number) {
  const workspaceId = await requireActiveWorkspaceId();
  await backendJson<void>(`/workspaces/${workspaceId}/members/${userId}`, {
    method: 'DELETE'
  });
}
