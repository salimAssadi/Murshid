import { HydrationBoundary, dehydrate, noop } from '@tanstack/react-query';
import { Suspense } from 'react';

import PageContainer from '@/components/layout/page-container';
import { Skeleton } from '@/components/ui/skeleton';
import { getSessionSnapshot } from '@/lib/session';
import { getQueryClient } from '@/lib/query-client';
import { listMembers } from '@/features/workspaces/api/data';
import { workspaceQueries } from '@/features/workspaces/api/queries';
import { CreateWorkspaceDialog } from '@/features/workspaces/components/create-workspace-dialog';
import { WorkspacesPage } from '@/features/workspaces/components/workspaces-page';

export const metadata = {
  title: 'Workspaces'
};

export default async function Page() {
  const session = await getSessionSnapshot();
  const queryClient = getQueryClient();

  void queryClient
    .query({
      ...workspaceQueries.session(),
      queryFn: async () => session
    })
    .catch(noop);

  if (session.workspace) {
    void queryClient
      .query({
        ...workspaceQueries.members(session.workspace.id),
        queryFn: () => listMembers(session.workspace!.id)
      })
      .catch(noop);
  }

  return (
    <PageContainer
      pageTitle='Workspaces'
      pageDescription='Create a workspace, switch the active one, and review members.'
      pageHeaderAction={<CreateWorkspaceDialog />}
    >
      <HydrationBoundary state={dehydrate(queryClient)}>
        <Suspense fallback={<Skeleton className='h-64' />}>
          <WorkspacesPage />
        </Suspense>
      </HydrationBoundary>
    </PageContainer>
  );
}
