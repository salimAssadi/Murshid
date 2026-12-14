import { apiClient } from '@/lib/api-client';
import type { LlmModel, LlmProvider, WorkspaceLlmSettings } from '@/types/murshid';
import type { UpdateLlmSettingsPayload } from './types';

export function listProviders() {
  return apiClient<LlmProvider[]>('/llm/providers');
}

export function listModels(kind?: 'chat' | 'embedding') {
  const query = kind ? `?kind=${kind}` : '';
  return apiClient<LlmModel[]>(`/llm/models${query}`);
}

export function getWorkspaceLlmSettings(workspaceId: number) {
  return apiClient<WorkspaceLlmSettings>(`/workspaces/${workspaceId}/llm-settings`);
}

export function updateWorkspaceLlmSettings(workspaceId: number, payload: UpdateLlmSettingsPayload) {
  return apiClient<WorkspaceLlmSettings>(`/workspaces/${workspaceId}/llm-settings`, {
    method: 'PATCH',
    body: JSON.stringify(payload)
  });
}
