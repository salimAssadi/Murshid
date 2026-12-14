import { NextResponse } from 'next/server';

import { listMembers } from '@/features/workspaces/api/data';
import { unauthorizedIfAnonymous } from '@/lib/api-auth';
import { jsonError } from '@/lib/server-api';

type Params = { params: Promise<{ workspaceId: string }> };

export async function GET(_request: Request, { params }: Params) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const workspaceId = Number((await params).workspaceId);
    if (!Number.isInteger(workspaceId) || workspaceId < 1) {
      return NextResponse.json({ detail: 'Invalid workspace id' }, { status: 400 });
    }

    return NextResponse.json(await listMembers(workspaceId));
  } catch (error) {
    return jsonError(error, 'Unable to load workspace members');
  }
}
