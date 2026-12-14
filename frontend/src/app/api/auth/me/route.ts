import { NextResponse } from 'next/server';

import { getCurrentUser } from '@/features/auth/api/data';
import { unauthorizedIfAnonymous } from '@/lib/api-auth';
import { jsonError } from '@/lib/server-api';

export async function GET() {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;
    const user = await getCurrentUser();
    return NextResponse.json(user);
  } catch (error) {
    return jsonError(error, 'Unable to load the current user');
  }
}
