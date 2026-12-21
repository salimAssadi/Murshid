import { apiClient } from '@/lib/api-client';
import type { BudgetUpdatePayload, UsageReport } from './types';

export function getWorkspaceUsage(workspaceId: number) {
  return apiClient<UsageReport>(`/workspaces/${workspaceId}/usage`);
}

export function updateWorkspaceBudget(workspaceId: number, payload: BudgetUpdatePayload) {
  return apiClient<UsageReport>(`/workspaces/${workspaceId}/usage/budget`, {
    method: 'PATCH',
    body: JSON.stringify(payload)
  });
}
