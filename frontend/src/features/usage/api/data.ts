import 'server-only';

import { backendJson } from '@/lib/server-api';
import type { BudgetUpdatePayload, UsageReport } from './types';

export function getWorkspaceUsage(workspaceId: number) {
  return backendJson<UsageReport>(`/workspaces/${workspaceId}/usage`);
}

export function updateWorkspaceBudget(workspaceId: number, payload: BudgetUpdatePayload) {
  return backendJson<UsageReport>(`/workspaces/${workspaceId}/usage/budget`, {
    method: 'PATCH',
    json: payload
  });
}
