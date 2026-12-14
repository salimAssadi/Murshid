import 'server-only';

import { cache } from 'react';

import { ApiError } from '@/lib/api-error';
import { getAccessToken } from '@/lib/auth-token';
import { backendJson } from '@/lib/server-api';
import type { User } from '@/types/murshid';

export type VerifiedSession = {
  isAuth: true;
  user: User;
};

/**
 * Data Access Layer.
 * Next.js recommends verifying the session next to the data source, not only
 * in proxy.ts. `cache()` memoizes `/auth/me` for one React render pass so
 * layout, page, and prefetch do not repeat the same FastAPI call.
 */
export const verifySession = cache(async (): Promise<VerifiedSession | null> => {
  const token = await getAccessToken();
  if (!token) return null;

  try {
    const user = await backendJson<User>('/auth/me');
    return { isAuth: true, user };
  } catch (error) {
    if (error instanceof ApiError && (error.status === 401 || error.status === 403)) {
      return null;
    }
    throw error;
  }
});
