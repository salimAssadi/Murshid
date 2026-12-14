import { apiClient } from '@/lib/api-client';
import type { SessionSnapshot } from '@/types/murshid';
import type { CreateWorkspacePayload, Workspace, WorkspaceMember } from './types';

export function getSession() {
  return apiClient<SessionSnapshot>('/session');
}

export function listWorkspaces() {
  return apiClient<Workspace[]>('/workspaces');
}

export function createWorkspace(payload: CreateWorkspacePayload) {
  return apiClient<Workspace>('/workspaces', {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export function switchWorkspace(workspaceId: number) {
  return apiClient<{ workspace_id: number }>('/session/workspace', {
    method: 'POST',
    body: JSON.stringify({ workspace_id: workspaceId })
  });
}

export function listMembers(workspaceId: number) {
  return apiClient<WorkspaceMember[]>(`/workspaces/${workspaceId}/members`);
}
