import { HydrationBoundary, dehydrate, noop } from '@tanstack/react-query';
import { Suspense } from 'react';

import { Skeleton } from '@/components/ui/skeleton';

import PageContainer from '@/components/layout/page-container';
import { listDocuments } from '@/features/documents/api/data';
import { documentQueries } from '@/features/documents/api/queries';
import { DocumentsPage } from '@/features/documents/components/documents-page';
import { getQueryClient } from '@/lib/query-client';
import { requireWorkspace } from '@/lib/session';

export const metadata = {
  title: 'Documents'
};

export default async function Page() {
  const session = await requireWorkspace();
  const workspaceId = session.workspace!.id;
  const queryClient = getQueryClient();

  void queryClient
    .query({
      ...documentQueries.list(workspaceId),
      queryFn: () => listDocuments(workspaceId)
    })
    .catch(noop);

  return (
    <PageContainer
      pageTitle='Documents'
      pageDescription={`Source files in ${session.workspace?.name ?? 'the active workspace'}.`}
    >
      <HydrationBoundary state={dehydrate(queryClient)}>
        <Suspense fallback={<Skeleton className='h-64' />}>
          <DocumentsPage workspaceId={workspaceId} />
        </Suspense>
      </HydrationBoundary>
    </PageContainer>
  );
}
