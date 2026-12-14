import { NextResponse } from 'next/server';

import { listProviders } from '@/features/llm-settings/api/data';
import { unauthorizedIfAnonymous } from '@/lib/api-auth';
import { jsonError } from '@/lib/server-api';

export async function GET() {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;
    return NextResponse.json(await listProviders());
  } catch (error) {
    return jsonError(error, 'Unable to load LLM providers');
  }
}
