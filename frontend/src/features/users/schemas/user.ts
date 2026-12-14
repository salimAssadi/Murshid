import * as z from 'zod';

import { WORKSPACE_ROLES } from '../api/types';

export const addMemberSchema = z.object({
  email: z.email('Please enter a valid email'),
  role: z.enum(WORKSPACE_ROLES, { message: 'Please select a workspace role' })
});

export const updateMemberSchema = z.object({
  role: z.enum(WORKSPACE_ROLES, { message: 'Please select a workspace role' })
});

export type AddMemberFormValues = z.infer<typeof addMemberSchema>;
export type UpdateMemberFormValues = z.infer<typeof updateMemberSchema>;
