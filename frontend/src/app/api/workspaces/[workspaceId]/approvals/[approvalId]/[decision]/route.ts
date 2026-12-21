import { NextResponse } from 'next/server';

import { decideApproval } from '@/features/copilot/api/data';
import { unauthorizedIfAnonymous } from '@/lib/api-auth';
import { jsonError } from '@/lib/server-api';

type Params = {
  params: Promise<{ workspaceId: string; approvalId: string; decision: string }>;
};

function parseId(value: string) {
  const id = Number(value);
  return Number.isInteger(id) && id > 0 ? id : null;
}

export async function POST(_request: Request, { params }: Params) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const resolved = await params;
    const workspaceId = parseId(resolved.workspaceId);
    const approvalId = parseId(resolved.approvalId);
    const decision = resolved.decision === 'approve' || resolved.decision === 'reject'
      ? resolved.decision
      : null;
    if (!workspaceId || !approvalId || !decision) {
      return NextResponse.json({ detail: 'Invalid approval path' }, { status: 400 });
    }

    return NextResponse.json(await decideApproval(workspaceId, approvalId, decision));
  } catch (error) {
    return jsonError(error, 'Unable to record the approval decision');
  }
}
