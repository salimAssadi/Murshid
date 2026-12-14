'use client';

import { useMutation, useQueryClient, useSuspenseQuery } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { toast } from 'sonner';

import { Icons } from '@/components/icons';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger
} from '@/components/ui/dropdown-menu';
import {
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  useSidebar
} from '@/components/ui/sidebar';
import { workspaceQueries } from '../api/queries';
import { switchWorkspace } from '../api/service';

export function WorkspaceSwitcher() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { isMobile, state } = useSidebar();
  const railMenu = state === 'collapsed' && !isMobile;
  const { data } = useSuspenseQuery(workspaceQueries.session());

  const mutation = useMutation({
    mutationFn: switchWorkspace,
    onSuccess: async () => {
      await queryClient.invalidateQueries();
      router.refresh();
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : 'Unable to switch workspace');
    }
  });

  const current = data?.workspace;
  const workspaces = data?.workspaces ?? [];

  return (
    <SidebarMenu>
      <SidebarMenuItem>
        <DropdownMenu>
          <DropdownMenuTrigger
            render={
              <SidebarMenuButton
                size='lg'
                className='data-popup-open:bg-sidebar-accent data-popup-open:text-sidebar-accent-foreground'
              />
            }
          >
            <div className='bg-sidebar-primary text-sidebar-primary-foreground flex size-8 items-center justify-center rounded-lg'>
              <Icons.workspace className='size-4' />
            </div>
            <div className='grid flex-1 text-left text-sm leading-tight'>
              <span className='truncate font-medium'>{current?.name ?? 'No workspace'}</span>
              <span className='text-muted-foreground truncate text-xs'>Murshid</span>
            </div>
            <Icons.chevronsUpDown className='ml-auto size-4' />
          </DropdownMenuTrigger>
          <DropdownMenuContent
            className={isMobile ? 'w-(--anchor-width) min-w-56' : 'w-64'}
            side={isMobile ? 'bottom' : 'right'}
            align='start'
            sideOffset={railMenu ? 16 : 8}
          >
            <DropdownMenuGroup>
              <DropdownMenuLabel>Workspaces</DropdownMenuLabel>
              {workspaces.map((workspace) => (
                <DropdownMenuItem
                  key={workspace.id}
                  onClick={() => mutation.mutate(workspace.id)}
                >
                  <Icons.workspace />
                  <span className='truncate'>{workspace.name}</span>
                  {workspace.id === current?.id && <Icons.check className='ml-auto' />}
                </DropdownMenuItem>
              ))}
            </DropdownMenuGroup>
            <DropdownMenuSeparator />
            <DropdownMenuGroup>
              <DropdownMenuItem onClick={() => router.push('/dashboard/workspaces')}>
                <Icons.add />
                Manage workspaces
              </DropdownMenuItem>
            </DropdownMenuGroup>
          </DropdownMenuContent>
        </DropdownMenu>
      </SidebarMenuItem>
    </SidebarMenu>
  );
}
