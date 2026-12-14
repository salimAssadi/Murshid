import { redirect } from 'next/navigation';

import { getActiveWorkspaceId } from '@/lib/auth-token';
import { verifySession } from '@/lib/dal';
import { listWorkspaces } from '@/features/workspaces/api/data';
import type { SessionSnapshot, User } from '@/types/murshid';

export async function requireUser(): Promise<User> {
  const session = await verifySession();
  if (!session) redirect('/auth/sign-in');
  return session.user;
}

export async function getSessionSnapshot(): Promise<SessionSnapshot> {
  const user = await requireUser();
  const workspaces = await listWorkspaces();
  const activeId = await getActiveWorkspaceId();
  const workspace =
    workspaces.find((item) => item.id === activeId) ?? workspaces[0] ?? null;

  return { user, workspace, workspaces };
}

export async function requireWorkspace() {
  const session = await getSessionSnapshot();
  if (!session.workspace) redirect('/dashboard/workspaces');
  return session;
}
