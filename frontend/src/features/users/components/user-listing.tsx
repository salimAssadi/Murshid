import { HydrationBoundary, dehydrate, noop } from '@tanstack/react-query';
import { getQueryClient } from '@/lib/query-client';
import { searchParamsCache } from '@/lib/searchparams';
import { getUsers } from '../api/data';
import { userQueries } from '../api/queries';
import { UsersTable } from './users-table';

export default function UserListingPage({
  workspaceId,
  canManage,
  ownerId
}: {
  workspaceId: number;
  canManage: boolean;
  ownerId: number;
}) {
  const page = searchParamsCache.get('page');
  const search = searchParamsCache.get('name');
  const pageLimit = searchParamsCache.get('perPage');
  const roles = searchParamsCache.get('role');
  const sort = searchParamsCache.get('sort');

  const filters = {
    page,
    limit: pageLimit,
    ...(search && { search }),
    ...(roles && { roles }),
    ...(sort.length > 0 && { sort: JSON.stringify(sort) })
  };

  const queryClient = getQueryClient();

  void queryClient
    .query({ ...userQueries.list(workspaceId, filters), queryFn: () => getUsers(filters) })
    .catch(noop);

  return (
    <HydrationBoundary state={dehydrate(queryClient)}>
      <UsersTable workspaceId={workspaceId} canManage={canManage} ownerId={ownerId} />
    </HydrationBoundary>
  );
}
