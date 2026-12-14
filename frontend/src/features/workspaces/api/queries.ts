import { queryOptions } from '@tanstack/react-query';

import { getSession, listMembers, listWorkspaces } from './service';

export const workspaceQueries = {
  session: () =>
    queryOptions({
      queryKey: ['session'],
      queryFn: getSession
    }),
  list: () =>
    queryOptions({
      queryKey: ['workspaces'],
      queryFn: listWorkspaces
    }),
  members: (workspaceId: number) =>
    queryOptions({
      queryKey: ['workspaces', workspaceId, 'members'],
      queryFn: () => listMembers(workspaceId)
    })
};
