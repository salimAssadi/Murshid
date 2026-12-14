import { NextResponse } from 'next/server';

import { askQuestion, listMessages } from '@/features/copilot/api/data';
import { askSchema } from '@/features/copilot/schemas/ask';
import { unauthorizedIfAnonymous } from '@/lib/api-auth';
import { jsonError } from '@/lib/server-api';

type Params = { params: Promise<{ workspaceId: string; conversationId: string }> };

function parseId(value: string) {
  const id = Number(value);
  return Number.isInteger(id) && id > 0 ? id : null;
}

export async function GET(_request: Request, { params }: Params) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const resolved = await params;
    const workspaceId = parseId(resolved.workspaceId);
    const conversationId = parseId(resolved.conversationId);
    if (!workspaceId || !conversationId) {
      return NextResponse.json({ detail: 'Invalid conversation path' }, { status: 400 });
    }

    return NextResponse.json(await listMessages(workspaceId, conversationId));
  } catch (error) {
    return jsonError(error, 'Unable to load messages');
  }
}

export async function POST(request: Request, { params }: Params) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const resolved = await params;
    const workspaceId = parseId(resolved.workspaceId);
    const conversationId = parseId(resolved.conversationId);
    if (!workspaceId || !conversationId) {
      return NextResponse.json({ detail: 'Invalid conversation path' }, { status: 400 });
    }

    const parsed = askSchema.safeParse(await request.json());
    if (!parsed.success) {
      return NextResponse.json(
        { detail: parsed.error.issues[0]?.message ?? 'Invalid question' },
        { status: 400 }
      );
    }

    return NextResponse.json(await askQuestion(workspaceId, conversationId, parsed.data), {
      status: 201
    });
  } catch (error) {
    return jsonError(error, 'Unable to answer the question');
  }
}
