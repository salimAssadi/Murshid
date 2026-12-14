import { z } from 'zod';

export const llmSettingsSchema = z.object({
  llm_model: z.string().trim().min(1, 'Choose a chat model.'),
  embedding_model: z.string().trim().min(1, 'Choose an embedding model.'),
  embedding_dimensions: z.number().int().min(1).max(4096),
  rag_top_k: z.number().int().min(1).max(20),
  api_base: z.string().trim().max(500),
  api_key: z.string().max(2000)
});

export type LlmSettingsFormValues = z.infer<typeof llmSettingsSchema>;
