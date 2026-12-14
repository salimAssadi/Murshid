import { z } from 'zod';

export const workspaceSchema = z.object({
  name: z.string().trim().min(2, 'Enter a workspace name.')
});

export type WorkspaceFormValues = z.infer<typeof workspaceSchema>;
