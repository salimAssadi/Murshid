import { NextResponse } from 'next/server';

import { createConversation, listConversations } from '@/features/copilot/api/data';
import { unauthorizedIfAnonymous } from '@/lib/api-auth';
import { jsonError } from '@/lib/server-api';

type Params = { params: Promise<{ workspaceId: string }> };

function parseWorkspaceId(value: string) {
  const workspaceId = Number(value);
  return Number.isInteger(workspaceId) && workspaceId > 0 ? workspaceId : null;
}

export async function GET(_request: Request, { params }: Params) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const workspaceId = parseWorkspaceId((await params).workspaceId);
    if (!workspaceId) {
      return NextResponse.json({ detail: 'Invalid workspace id' }, { status: 400 });
    }

    return NextResponse.json(await listConversations(workspaceId));
  } catch (error) {
    return jsonError(error, 'Unable to load conversations');
  }
}

export async function POST(request: Request, { params }: Params) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const workspaceId = parseWorkspaceId((await params).workspaceId);
    if (!workspaceId) {
      return NextResponse.json({ detail: 'Invalid workspace id' }, { status: 400 });
    }

    const body = (await request.json().catch(() => ({}))) as { title?: string };
    const title = typeof body.title === 'string' && body.title.trim() ? body.title.trim() : undefined;

    return NextResponse.json(await createConversation(workspaceId, { title }), { status: 201 });
  } catch (error) {
    return jsonError(error, 'Unable to create the conversation');
  }
}
