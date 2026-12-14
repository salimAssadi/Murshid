import 'server-only';

import { backendJson } from '@/lib/server-api';
import type { LlmModel, LlmProvider, WorkspaceLlmSettings } from '@/types/murshid';
import type { UpdateLlmSettingsPayload } from './types';

export function listProviders() {
  return backendJson<LlmProvider[]>('/llm/providers');
}

export function listModels(kind?: 'chat' | 'embedding') {
  const query = kind ? `?kind=${kind}` : '';
  return backendJson<LlmModel[]>(`/llm/models${query}`);
}

export function getWorkspaceLlmSettings(workspaceId: number) {
  return backendJson<WorkspaceLlmSettings>(`/workspaces/${workspaceId}/llm-settings`);
}

export function updateWorkspaceLlmSettings(workspaceId: number, payload: UpdateLlmSettingsPayload) {
  return backendJson<WorkspaceLlmSettings>(`/workspaces/${workspaceId}/llm-settings`, {
    method: 'PATCH',
    json: payload
  });
}
