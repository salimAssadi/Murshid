import 'server-only';

import { cache } from 'react';
import { cookies } from 'next/headers';

import { TOKEN_COOKIE, WORKSPACE_COOKIE } from '@/lib/cookies';

export const getAccessToken = cache(async () => {
  return (await cookies()).get(TOKEN_COOKIE)?.value ?? null;
});

export const getActiveWorkspaceId = cache(async () => {
  const raw = (await cookies()).get(WORKSPACE_COOKIE)?.value;
  if (!raw) return null;
  const id = Number(raw);
  return Number.isInteger(id) && id > 0 ? id : null;
});
