import { HydrationBoundary, dehydrate, noop } from '@tanstack/react-query';
import { Suspense } from 'react';

import PageContainer from '@/components/layout/page-container';
import { Skeleton } from '@/components/ui/skeleton';
import { listConversations } from '@/features/copilot/api/data';
import { copilotQueries } from '@/features/copilot/api/queries';
import { CopilotPage } from '@/features/copilot/components/copilot-page';
import { getQueryClient } from '@/lib/query-client';
import { requireWorkspace } from '@/lib/session';

export const metadata = {
  title: 'Copilot'
};

export default async function Page() {
  const session = await requireWorkspace();
  const workspaceId = session.workspace!.id;
  const queryClient = getQueryClient();

  void queryClient
    .query({
      ...copilotQueries.conversations(workspaceId),
      queryFn: () => listConversations(workspaceId)
    })
    .catch(noop);

  return (
    <PageContainer
      pageTitle='Copilot'
      pageDescription={`Cited answers from documents in ${session.workspace?.name ?? 'the active workspace'}.`}
    >
      <HydrationBoundary state={dehydrate(queryClient)}>
        <Suspense fallback={<Skeleton className='h-[70vh]' />}>
          <CopilotPage workspaceId={workspaceId} />
        </Suspense>
      </HydrationBoundary>
    </PageContainer>
  );
}
