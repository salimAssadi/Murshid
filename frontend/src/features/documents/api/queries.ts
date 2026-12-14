import { queryOptions } from '@tanstack/react-query';

import { listDocuments } from './service';

export const documentQueries = {
  list: (workspaceId: number) =>
    queryOptions({
      queryKey: ['workspaces', workspaceId, 'documents'],
      queryFn: () => listDocuments(workspaceId)
    })
};
