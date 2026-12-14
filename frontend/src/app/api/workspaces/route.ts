import { NextResponse } from 'next/server';

import { createWorkspace, listWorkspaces } from '@/features/workspaces/api/data';
import { workspaceSchema } from '@/features/workspaces/schemas/workspace';
import { unauthorizedIfAnonymous } from '@/lib/api-auth';
import { jsonError } from '@/lib/server-api';

export async function GET() {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;
    return NextResponse.json(await listWorkspaces());
  } catch (error) {
    return jsonError(error, 'Unable to load workspaces');
  }
}

export async function POST(request: Request) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const parsed = workspaceSchema.safeParse(await request.json());
    if (!parsed.success) {
      return NextResponse.json(
        { detail: parsed.error.issues[0]?.message ?? 'Invalid workspace payload' },
        { status: 400 }
      );
    }

    return NextResponse.json(await createWorkspace(parsed.data), { status: 201 });
  } catch (error) {
    return jsonError(error, 'Unable to create the workspace');
  }
}
