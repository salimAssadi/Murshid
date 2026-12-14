import { z } from 'zod';

export const askSchema = z.object({
  question: z.string().trim().min(1, 'Enter a question.').max(4000)
});

export type AskFormValues = z.infer<typeof askSchema>;
