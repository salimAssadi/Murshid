import 'server-only';

import { backendJson } from '@/lib/server-api';
import type { Workspace, WorkspaceMember } from '@/types/murshid';
import type { CreateWorkspacePayload } from './types';

export function listWorkspaces() {
  return backendJson<Workspace[]>('/workspaces');
}

export function createWorkspace(payload: CreateWorkspacePayload) {
  return backendJson<Workspace>('/workspaces', {
    method: 'POST',
    json: payload
  });
}

export function getWorkspace(workspaceId: number) {
  return backendJson<Workspace>(`/workspaces/${workspaceId}`);
}

export function listMembers(workspaceId: number) {
  return backendJson<WorkspaceMember[]>(`/workspaces/${workspaceId}/members`);
}
