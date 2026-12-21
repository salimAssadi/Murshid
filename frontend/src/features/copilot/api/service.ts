import { apiClient } from '@/lib/api-client';
import type { ApprovalDecision, AskResponse, ChatMessage, Conversation } from '@/types/murshid';
import type { AskPayload, CreateConversationPayload } from './types';

export function listConversations(workspaceId: number) {
  return apiClient<Conversation[]>(`/workspaces/${workspaceId}/conversations`);
}

export function createConversation(workspaceId: number, payload: CreateConversationPayload) {
  return apiClient<Conversation>(`/workspaces/${workspaceId}/conversations`, {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export function listMessages(workspaceId: number, conversationId: number) {
  return apiClient<ChatMessage[]>(
    `/workspaces/${workspaceId}/conversations/${conversationId}/messages`
  );
}

export function askQuestion(workspaceId: number, conversationId: number, payload: AskPayload) {
  return apiClient<AskResponse>(
    `/workspaces/${workspaceId}/conversations/${conversationId}/messages`,
    { method: 'POST', body: JSON.stringify(payload) }
  );
}

export function decideApproval(
  workspaceId: number,
  approvalId: number,
  decision: 'approve' | 'reject'
) {
  return apiClient<ApprovalDecision>(
    `/workspaces/${workspaceId}/approvals/${approvalId}/${decision}`,
    { method: 'POST' }
  );
}
