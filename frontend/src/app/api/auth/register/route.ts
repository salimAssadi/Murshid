import { NextResponse } from 'next/server';

import { registerAccount } from '@/features/auth/api/data';
import { registerSchema } from '@/features/auth/schemas/auth';
import { sessionCookieOptions } from '@/lib/auth-cookies';
import { TOKEN_COOKIE } from '@/lib/cookies';
import { jsonError } from '@/lib/server-api';

export async function POST(request: Request) {
  try {
    const parsed = registerSchema.safeParse(await request.json());
    if (!parsed.success) {
      return NextResponse.json(
        { detail: parsed.error.issues[0]?.message ?? 'Invalid registration payload' },
        { status: 400 }
      );
    }

    const data = await registerAccount(parsed.data);
    const response = NextResponse.json({ user: data.user }, { status: 201 });
    response.cookies.set(TOKEN_COOKIE, data.access_token, sessionCookieOptions());
    return response;
  } catch (error) {
    return jsonError(error, 'Unable to create the account');
  }
}
