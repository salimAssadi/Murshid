import { NextResponse } from 'next/server';

import { sessionCookieOptions } from '@/lib/auth-cookies';
import { TOKEN_COOKIE, WORKSPACE_COOKIE } from '@/lib/cookies';

export async function POST() {
  const response = NextResponse.json({ ok: true });
  const expired = { ...sessionCookieOptions(), maxAge: 0 };
  response.cookies.set(TOKEN_COOKIE, '', expired);
  response.cookies.set(WORKSPACE_COOKIE, '', expired);
  return response;
}
