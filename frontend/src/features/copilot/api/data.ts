import 'server-only';

import { backendJson } from '@/lib/server-api';
import type { ApprovalDecision, AskResponse, ChatMessage, Conversation } from '@/types/murshid';
import type { AskPayload, CreateConversationPayload } from './types';

export function listConversations(workspaceId: number) {
  return backendJson<Conversation[]>(`/workspaces/${workspaceId}/conversations`);
}

export function createConversation(workspaceId: number, payload: CreateConversationPayload) {
  return backendJson<Conversation>(`/workspaces/${workspaceId}/conversations`, {
    method: 'POST',
    json: payload
  });
}

export function listMessages(workspaceId: number, conversationId: number) {
  return backendJson<ChatMessage[]>(
    `/workspaces/${workspaceId}/conversations/${conversationId}/messages`
  );
}

export function askQuestion(workspaceId: number, conversationId: number, payload: AskPayload) {
  return backendJson<AskResponse>(
    `/workspaces/${workspaceId}/conversations/${conversationId}/messages`,
    { method: 'POST', json: payload }
  );
}

export function decideApproval(
  workspaceId: number,
  approvalId: number,
  decision: 'approve' | 'reject'
) {
  return backendJson<ApprovalDecision>(
    `/workspaces/${workspaceId}/approvals/${approvalId}/${decision}`,
    { method: 'POST' }
  );
}
