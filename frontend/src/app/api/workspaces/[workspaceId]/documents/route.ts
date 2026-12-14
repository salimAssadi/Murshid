import { NextResponse } from 'next/server';

import { listDocuments, uploadDocument } from '@/features/documents/api/data';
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

    return NextResponse.json(await listDocuments(workspaceId));
  } catch (error) {
    return jsonError(error, 'Unable to load documents');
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

    const form = await request.formData();
    const file = form.get('file');
    if (!(file instanceof File) || file.size === 0) {
      return NextResponse.json({ detail: 'A file is required' }, { status: 400 });
    }

    return NextResponse.json(await uploadDocument(workspaceId, file), { status: 201 });
  } catch (error) {
    return jsonError(error, 'Unable to upload the document');
  }
}
