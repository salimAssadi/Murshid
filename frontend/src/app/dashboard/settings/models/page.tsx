import { HydrationBoundary, dehydrate, noop } from '@tanstack/react-query';
import { Suspense } from 'react';

import { Skeleton } from '@/components/ui/skeleton';

import {
  getWorkspaceLlmSettings,
  listModels,
  listProviders
} from '@/features/llm-settings/api/data';
import { llmQueries } from '@/features/llm-settings/api/queries';
import { LlmSettingsForm } from '@/features/llm-settings/components/llm-settings-form';
import { getQueryClient } from '@/lib/query-client';
import { requireWorkspace } from '@/lib/session';

export const metadata = {
  title: 'Model settings'
};

export default async function Page() {
  const session = await requireWorkspace();
  const workspaceId = session.workspace!.id;
  const queryClient = getQueryClient();

  void queryClient
    .query({
      ...llmQueries.settings(workspaceId),
      queryFn: () => getWorkspaceLlmSettings(workspaceId)
    })
    .catch(noop);
  void queryClient.query({ ...llmQueries.providers(), queryFn: listProviders }).catch(noop);
  void queryClient
    .query({ ...llmQueries.models('chat'), queryFn: () => listModels('chat') })
    .catch(noop);
  void queryClient
    .query({ ...llmQueries.models('embedding'), queryFn: () => listModels('embedding') })
    .catch(noop);

  return (
    <HydrationBoundary state={dehydrate(queryClient)}>
      <Suspense fallback={<Skeleton className='h-80' />}>
        <LlmSettingsForm workspaceId={workspaceId} />
      </Suspense>
    </HydrationBoundary>
  );
}
