import type { AskResponse, ChatMessage, Conversation } from '@/types/murshid';

export type { AskResponse, ChatMessage, Conversation };

export type CreateConversationPayload = {
  title?: string;
};

export type AskPayload = {
  question: string;
};
