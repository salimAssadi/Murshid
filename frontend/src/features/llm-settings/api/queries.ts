import { queryOptions } from '@tanstack/react-query';

import { getWorkspaceLlmSettings, listModels, listProviders } from './service';

export const llmQueries = {
  providers: () =>
    queryOptions({
      queryKey: ['llm', 'providers'],
      queryFn: listProviders
    }),
  models: (kind?: 'chat' | 'embedding') =>
    queryOptions({
      queryKey: ['llm', 'models', kind ?? 'all'],
      queryFn: () => listModels(kind)
    }),
  settings: (workspaceId: number) =>
    queryOptions({
      queryKey: ['workspaces', workspaceId, 'llm-settings'],
      queryFn: () => getWorkspaceLlmSettings(workspaceId)
    })
};
