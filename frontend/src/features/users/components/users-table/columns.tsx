'use client';

import { Badge } from '@/components/ui/badge';
import { DataTableColumnHeader } from '@/components/data-table/data-table-column-header';
import type { User } from '../../api/types';
import type { ColumnDef } from '@tanstack/react-table';
import type { DataTableFeatures } from '@/lib/data-table-features';
import { Icons } from '@/components/icons';
import { CellAction } from './cell-action';
import { ROLE_OPTIONS } from './options';

export function getUserColumns({
  canManage,
  ownerId
}: {
  canManage: boolean;
  ownerId: number;
}): ColumnDef<DataTableFeatures, User>[] {
  const columns: ColumnDef<DataTableFeatures, User>[] = [
    {
      id: 'name',
      accessorFn: (row) => row.full_name,
      header: ({ column }) => <DataTableColumnHeader column={column} label='Name' />,
      cell: ({ row }) => (
        <div className='flex flex-col'>
          <span className='font-medium'>{row.original.full_name}</span>
          <span className='text-muted-foreground text-xs'>{row.original.email}</span>
        </div>
      ),
      meta: {
        label: 'Name',
        placeholder: 'Search members...',
        variant: 'text' as const,
        icon: Icons.text
      },
      enableColumnFilter: true
    },
    {
      id: 'role',
      accessorKey: 'role',
      enableSorting: false,
      header: ({ column }) => <DataTableColumnHeader column={column} label='Role' />,
      cell: ({ cell }) => (
        <Badge variant='outline' className='capitalize'>
          {cell.getValue<User['role']>()}
        </Badge>
      ),
      enableColumnFilter: true,
      meta: {
        label: 'Role',
        variant: 'multiSelect' as const,
        options: ROLE_OPTIONS
      }
    },
    {
      accessorKey: 'created_at',
      header: ({ column }) => <DataTableColumnHeader column={column} label='Joined' />,
      cell: ({ cell }) => cell.getValue<string>().slice(0, 10)
    }
  ];

  if (canManage) {
    columns.push({
      id: 'actions',
      cell: ({ row }) => <CellAction data={row.original} ownerId={ownerId} />
    });
  }

  return columns;
}
