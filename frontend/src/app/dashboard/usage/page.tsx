import { HydrationBoundary, dehydrate } from '@tanstack/react-query';
import { Suspense } from 'react';

import PageContainer from '@/components/layout/page-container';
import { Skeleton } from '@/components/ui/skeleton';
import { getWorkspaceUsage } from '@/features/usage/api/data';
import { usageQueries } from '@/features/usage/api/queries';
import { UsagePage } from '@/features/usage/components/usage-page';
import { getQueryClient } from '@/lib/query-client';
import { requireWorkspace } from '@/lib/session';

export const metadata = {
  title: 'Usage'
};

export default async function Page() {
  const session = await requireWorkspace();
  const workspaceId = session.workspace!.id;
  const queryClient = getQueryClient();

  await queryClient.query({
    ...usageQueries.report(workspaceId),
    queryFn: () => getWorkspaceUsage(workspaceId)
  });

  return (
    <PageContainer
      pageTitle='Usage'
      pageDescription={`Today’s tokens, latency, and estimated cost for ${session.workspace?.name ?? 'the active workspace'}.`}
    >
      <HydrationBoundary state={dehydrate(queryClient)}>
        <Suspense fallback={<Skeleton className='h-64' />}>
          <UsagePage workspaceId={workspaceId} userId={session.user.id} />
        </Suspense>
      </HydrationBoundary>
    </PageContainer>
  );
}
