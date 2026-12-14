import { NextResponse } from 'next/server';

import { getWorkspace } from '@/features/workspaces/api/data';
import { unauthorizedIfAnonymous } from '@/lib/api-auth';
import { sessionCookieOptions } from '@/lib/auth-cookies';
import { WORKSPACE_COOKIE } from '@/lib/cookies';
import { jsonError } from '@/lib/server-api';

export async function POST(request: Request) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const body = (await request.json()) as { workspace_id?: number };
    const workspaceId = Number(body.workspace_id);
    if (!Number.isInteger(workspaceId) || workspaceId < 1) {
      return NextResponse.json({ detail: 'workspace_id is required' }, { status: 400 });
    }

    await getWorkspace(workspaceId);
    const response = NextResponse.json({ workspace_id: workspaceId });
    response.cookies.set(WORKSPACE_COOKIE, String(workspaceId), sessionCookieOptions());
    return response;
  } catch (error) {
    return jsonError(error, 'Unable to switch workspace');
  }
}
