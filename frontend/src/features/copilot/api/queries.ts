import { queryOptions } from '@tanstack/react-query';

import { listConversations, listMessages } from './service';

export const copilotQueries = {
  conversations: (workspaceId: number) =>
    queryOptions({
      queryKey: ['workspaces', workspaceId, 'conversations'],
      queryFn: () => listConversations(workspaceId)
    }),
  messages: (workspaceId: number, conversationId: number) =>
    queryOptions({
      queryKey: ['workspaces', workspaceId, 'conversations', conversationId, 'messages'],
      queryFn: () => listMessages(workspaceId, conversationId)
    })
};
