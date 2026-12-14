import type { LlmModel, LlmProvider, WorkspaceLlmSettings } from '@/types/murshid';

export type { LlmModel, LlmProvider, WorkspaceLlmSettings };

export type UpdateLlmSettingsPayload = {
  llm_model?: string;
  embedding_model?: string;
  embedding_dimensions?: number;
  rag_top_k?: number;
  api_base?: string | null;
  api_key?: string | null;
};
