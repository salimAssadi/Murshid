import { NextResponse } from 'next/server';

import { updateWorkspaceBudget } from '@/features/usage/api/data';
import { unauthorizedIfAnonymous } from '@/lib/api-auth';
import { jsonError } from '@/lib/server-api';

type Params = { params: Promise<{ workspaceId: string }> };

function parseWorkspaceId(value: string) {
  const workspaceId = Number(value);
  return Number.isInteger(workspaceId) && workspaceId > 0 ? workspaceId : null;
}

export async function PATCH(request: Request, { params }: Params) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const workspaceId = parseWorkspaceId((await params).workspaceId);
    if (!workspaceId) {
      return NextResponse.json({ detail: 'Invalid workspace id' }, { status: 400 });
    }

    const body = (await request.json()) as { daily_budget_usd?: number | null };
    if (!Object.prototype.hasOwnProperty.call(body, 'daily_budget_usd')) {
      return NextResponse.json({ detail: 'daily_budget_usd is required' }, { status: 422 });
    }
    const value = body.daily_budget_usd ?? null;
    if (value !== null && (typeof value !== 'number' || Number.isNaN(value) || value < 0)) {
      return NextResponse.json({ detail: 'Invalid daily budget' }, { status: 400 });
    }

    return NextResponse.json(
      await updateWorkspaceBudget(workspaceId, { daily_budget_usd: value })
    );
  } catch (error) {
    return jsonError(error, 'Unable to save budget');
  }
}
