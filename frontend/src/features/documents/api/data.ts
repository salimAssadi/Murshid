import 'server-only';

import { backendFetch, backendJson } from '@/lib/server-api';
import { ApiError, readErrorMessage } from '@/lib/api-error';
import type { DocumentItem, DocumentListResponse } from '@/types/murshid';

export function listDocuments(workspaceId: number) {
  return backendJson<DocumentListResponse>(`/workspaces/${workspaceId}/documents`);
}

export async function uploadDocument(workspaceId: number, file: File) {
  const body = new FormData();
  body.append('file', file);
  const response = await backendFetch(`/workspaces/${workspaceId}/documents`, {
    method: 'POST',
    body
  });
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(readErrorMessage(payload, 'Unable to upload the document'), response.status);
  }
  return payload as DocumentItem;
}

export function reprocessDocument(workspaceId: number, documentId: number) {
  return backendJson<DocumentItem>(
    `/workspaces/${workspaceId}/documents/${documentId}/reprocess`,
    { method: 'POST' }
  );
}

export function deleteDocument(workspaceId: number, documentId: number) {
  return backendJson<void>(`/workspaces/${workspaceId}/documents/${documentId}`, {
    method: 'DELETE'
  });
}
