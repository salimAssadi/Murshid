import { NextResponse } from 'next/server';

import { listModels } from '@/features/llm-settings/api/data';
import { unauthorizedIfAnonymous } from '@/lib/api-auth';
import { jsonError } from '@/lib/server-api';

export async function GET(request: Request) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const kind = new URL(request.url).searchParams.get('kind');
    if (kind && kind !== 'chat' && kind !== 'embedding') {
      return NextResponse.json({ detail: 'kind must be chat or embedding' }, { status: 400 });
    }

    return NextResponse.json(await listModels(kind === 'chat' || kind === 'embedding' ? kind : undefined));
  } catch (error) {
    return jsonError(error, 'Unable to load LLM models');
  }
}
