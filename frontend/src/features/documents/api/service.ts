import { apiClient } from '@/lib/api-client';
import type { DocumentItem, DocumentListResponse } from '@/types/murshid';

export function listDocuments(workspaceId: number) {
  return apiClient<DocumentListResponse>(`/workspaces/${workspaceId}/documents`);
}

export function uploadDocument(workspaceId: number, file: File) {
  const body = new FormData();
  body.append('file', file);
  return apiClient<DocumentItem>(`/workspaces/${workspaceId}/documents`, {
    method: 'POST',
    body
  });
}

export function reprocessDocument(workspaceId: number, documentId: number) {
  return apiClient<DocumentItem>(
    `/workspaces/${workspaceId}/documents/${documentId}/reprocess`,
    { method: 'POST' }
  );
}

export function deleteDocument(workspaceId: number, documentId: number) {
  return apiClient<void>(`/workspaces/${workspaceId}/documents/${documentId}`, {
    method: 'DELETE'
  });
}
