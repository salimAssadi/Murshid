import { NextResponse } from 'next/server';

import { listWorkspaces } from '@/features/workspaces/api/data';
import { unauthorizedIfAnonymous } from '@/lib/api-auth';
import { sessionCookieOptions } from '@/lib/auth-cookies';
import { WORKSPACE_COOKIE } from '@/lib/cookies';
import { getActiveWorkspaceId } from '@/lib/auth-token';
import { verifySession } from '@/lib/dal';
import { jsonError } from '@/lib/server-api';
import type { SessionSnapshot } from '@/types/murshid';

export async function GET() {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const session = await verifySession();
    if (!session) {
      return NextResponse.json({ detail: 'Not authenticated' }, { status: 401 });
    }

    const workspaces = await listWorkspaces();
    const activeId = await getActiveWorkspaceId();
    const workspace =
      workspaces.find((item) => item.id === activeId) ?? workspaces[0] ?? null;

    const payload: SessionSnapshot = { user: session.user, workspace, workspaces };
    const response = NextResponse.json(payload);

    if (workspace && workspace.id !== activeId) {
      response.cookies.set(WORKSPACE_COOKIE, String(workspace.id), sessionCookieOptions());
    }

    return response;
  } catch (error) {
    return jsonError(error, 'Unable to load the session');
  }
}
