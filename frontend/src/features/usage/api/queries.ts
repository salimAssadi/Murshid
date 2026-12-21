import { queryOptions } from '@tanstack/react-query';

import { getWorkspaceUsage } from './service';

export const usageQueries = {
  report: (workspaceId: number) =>
    queryOptions({
      queryKey: ['workspaces', workspaceId, 'usage'],
      queryFn: () => getWorkspaceUsage(workspaceId)
    })
};
