import 'server-only';

import { NextResponse } from 'next/server';

import { verifySession } from '@/lib/dal';

/**
 * Route handlers are public HTTP endpoints. Proxy only checks that a cookie
 * exists; this is the secure check that the FastAPI token is still valid.
 */
export async function unauthorizedIfAnonymous() {
  const session = await verifySession();
  if (!session) {
    return NextResponse.json({ detail: 'Not authenticated' }, { status: 401 });
  }
  return null;
}
