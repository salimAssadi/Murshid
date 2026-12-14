'use client';

import { useMutation, useQueryClient, useSuspenseQuery } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { Suspense } from 'react';
import { toast } from 'sonner';

import { Icons } from '@/components/icons';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle
} from '@/components/ui/card';
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle
} from '@/components/ui/empty';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow
} from '@/components/ui/table';
import { workspaceQueries } from '../api/queries';
import { switchWorkspace } from '../api/service';
import { CreateWorkspaceDialog } from './create-workspace-dialog';

export function WorkspacesPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const sessionQuery = useSuspenseQuery(workspaceQueries.session());
  const workspace = sessionQuery.data.workspace;

  const mutation = useMutation({
    mutationFn: switchWorkspace,
    onSuccess: async () => {
      await queryClient.invalidateQueries();
      toast.success('Workspace selected');
      router.refresh();
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : 'Unable to switch workspace');
    }
  });

  const workspaces = sessionQuery.data.workspaces;

  if (workspaces.length === 0) {
    return (
      <Empty className='border'>
        <EmptyHeader>
          <EmptyMedia variant='icon'>
            <Icons.workspace />
          </EmptyMedia>
          <EmptyTitle>No workspaces yet</EmptyTitle>
          <EmptyDescription>
            Create a workspace before uploading documents or starting a cited conversation.
          </EmptyDescription>
        </EmptyHeader>
        <EmptyContent>
          <CreateWorkspaceDialog />
        </EmptyContent>
      </Empty>
    );
  }

  return (
    <div className='flex flex-col gap-6'>
      <div className='grid gap-4 md:grid-cols-2 xl:grid-cols-3'>
        {workspaces.map((item) => {
          const active = item.id === workspace?.id;
          return (
            <Card key={item.id}>
              <CardHeader>
                <CardTitle>{item.name}</CardTitle>
                <CardDescription>Created {item.created_at.slice(0, 10)}</CardDescription>
              </CardHeader>
              <CardContent>
                {active ? <Badge>Active</Badge> : <Badge variant='secondary'>Available</Badge>}
              </CardContent>
              <CardFooter className='justify-end gap-2'>
                <Button
                  variant={active ? 'secondary' : 'default'}
                  disabled={active || mutation.isPending}
                  onClick={() => mutation.mutate(item.id)}
                >
                  {active ? 'Current workspace' : 'Use workspace'}
                </Button>
              </CardFooter>
            </Card>
          );
        })}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Members</CardTitle>
          <CardDescription>
            People who can open documents and conversations in the active workspace.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Suspense fallback={<Skeleton className='h-32' />}>
            {workspace ? <WorkspaceMembersTable workspaceId={workspace.id} /> : null}
          </Suspense>
        </CardContent>
      </Card>
    </div>
  );
}

function WorkspaceMembersTable({ workspaceId }: { workspaceId: number }) {
  const membersQuery = useSuspenseQuery(workspaceQueries.members(workspaceId));

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Name</TableHead>
          <TableHead>Email</TableHead>
          <TableHead>Role</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {membersQuery.data.map((member) => (
          <TableRow key={member.id}>
            <TableCell>{member.full_name ?? '—'}</TableCell>
            <TableCell>{member.email ?? '—'}</TableCell>
            <TableCell className='capitalize'>{member.role}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
