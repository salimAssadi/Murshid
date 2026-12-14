'use client';

import { useDeferredValue, useMemo } from 'react';

import { DataTable } from '@/components/data-table/data-table';
import { DataTableToolbar } from '@/components/data-table/data-table-toolbar';
import { useDataTable } from '@/hooks/use-data-table';
import { cn } from '@/lib/utils';
import { useSuspenseQuery } from '@tanstack/react-query';
import { parseAsInteger, useQueryStates } from 'nuqs';
import {
  getColumnFilterParser,
  getSortingStateParser,
  serializeColumnFilter
} from '@/lib/data-table-parsers';
import type { ColumnFilterItem } from '@/lib/data-table-types';
import { userQueries } from '../../api/queries';
import { getUserColumns } from './columns';

const urlValue = (filters: ColumnFilterItem[] | null) =>
  filters?.[0] ? serializeColumnFilter(filters[0]) : undefined;

export function UsersTable({
  workspaceId,
  canManage,
  ownerId
}: {
  workspaceId: number;
  canManage: boolean;
  ownerId: number;
}) {
  const [params] = useQueryStates({
    page: parseAsInteger.withDefault(1),
    perPage: parseAsInteger.withDefault(10),
    name: getColumnFilterParser('name', 'text'),
    role: getColumnFilterParser('role', 'multiSelect'),
    sort: getSortingStateParser().withDefault([])
  });

  const filters = {
    page: params.page,
    limit: params.perPage,
    ...(urlValue(params.name) && { search: urlValue(params.name) }),
    ...(urlValue(params.role) && { roles: urlValue(params.role) }),
    ...(params.sort.length > 0 && { sort: JSON.stringify(params.sort) })
  };

  const key = JSON.stringify(filters);
  const shownKey = useDeferredValue(key);
  const isStale = key !== shownKey;
  const { data } = useSuspenseQuery(
    userQueries.list(workspaceId, JSON.parse(shownKey) as typeof filters)
  );
  const columns = useMemo(() => getUserColumns({ canManage, ownerId }), [canManage, ownerId]);

  const pageCount = Math.max(1, Math.ceil(data.total_users / params.perPage));

  const { table } = useDataTable({
    data: data.users,
    columns,
    pageCount,
    shallow: true,
    debounceMs: 500,
    initialState: {
      columnPinning: { start: [], end: canManage ? ['actions'] : [] }
    }
  });

  return (
    <DataTable
      table={table}
      aria-busy={isStale}
      className={cn('transition-opacity', isStale && 'opacity-60 delay-150')}
    >
      <DataTableToolbar table={table} />
    </DataTable>
  );
}
