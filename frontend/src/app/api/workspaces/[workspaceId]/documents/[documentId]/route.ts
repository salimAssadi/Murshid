import { NextResponse } from 'next/server';

import { deleteDocument } from '@/features/documents/api/data';
import { unauthorizedIfAnonymous } from '@/lib/api-auth';
import { jsonError } from '@/lib/server-api';

type Params = { params: Promise<{ workspaceId: string; documentId: string }> };

function parseId(value: string) {
  const id = Number(value);
  return Number.isInteger(id) && id > 0 ? id : null;
}

export async function DELETE(_request: Request, { params }: Params) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const resolved = await params;
    const workspaceId = parseId(resolved.workspaceId);
    const documentId = parseId(resolved.documentId);
    if (!workspaceId || !documentId) {
      return NextResponse.json({ detail: 'Invalid document path' }, { status: 400 });
    }

    await deleteDocument(workspaceId, documentId);
    return new NextResponse(null, { status: 204 });
  } catch (error) {
    return jsonError(error, 'Unable to delete the document');
  }
}
