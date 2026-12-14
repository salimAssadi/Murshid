import { NextResponse } from 'next/server';

import { loginWithPassword } from '@/features/auth/api/data';
import { loginSchema } from '@/features/auth/schemas/auth';
import { sessionCookieOptions } from '@/lib/auth-cookies';
import { TOKEN_COOKIE } from '@/lib/cookies';
import { jsonError } from '@/lib/server-api';

export async function POST(request: Request) {
  try {
    const parsed = loginSchema.safeParse(await request.json());
    if (!parsed.success) {
      return NextResponse.json(
        { detail: parsed.error.issues[0]?.message ?? 'Invalid sign-in payload' },
        { status: 400 }
      );
    }

    const data = await loginWithPassword(parsed.data);
    const response = NextResponse.json({ user: data.user });
    response.cookies.set(TOKEN_COOKIE, data.access_token, sessionCookieOptions());
    return response;
  } catch (error) {
    return jsonError(error, 'Unable to sign in');
  }
}
