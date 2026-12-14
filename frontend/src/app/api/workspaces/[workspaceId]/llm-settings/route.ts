import { NextResponse } from 'next/server';

import {
  getWorkspaceLlmSettings,
  updateWorkspaceLlmSettings
} from '@/features/llm-settings/api/data';
import { llmSettingsSchema } from '@/features/llm-settings/schemas/settings';
import { z } from 'zod';
import { unauthorizedIfAnonymous } from '@/lib/api-auth';
import { jsonError } from '@/lib/server-api';

type Params = { params: Promise<{ workspaceId: string }> };

function parseWorkspaceId(value: string) {
  const workspaceId = Number(value);
  return Number.isInteger(workspaceId) && workspaceId > 0 ? workspaceId : null;
}

export async function GET(_request: Request, { params }: Params) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const workspaceId = parseWorkspaceId((await params).workspaceId);
    if (!workspaceId) {
      return NextResponse.json({ detail: 'Invalid workspace id' }, { status: 400 });
    }

    return NextResponse.json(await getWorkspaceLlmSettings(workspaceId));
  } catch (error) {
    return jsonError(error, 'Unable to load model settings');
  }
}

export async function PATCH(request: Request, { params }: Params) {
  try {
    const denied = await unauthorizedIfAnonymous();
    if (denied) return denied;

    const workspaceId = parseWorkspaceId((await params).workspaceId);
    if (!workspaceId) {
      return NextResponse.json({ detail: 'Invalid workspace id' }, { status: 400 });
    }

    const parsed = llmSettingsSchema
      .partial()
      .extend({ api_base: z.string().trim().max(500).nullable().optional() })
      .safeParse(await request.json());
    if (!parsed.success) {
      return NextResponse.json(
        { detail: parsed.error.issues[0]?.message ?? 'Invalid model settings' },
        { status: 400 }
      );
    }

    const payload = {
      ...parsed.data,
      api_base: parsed.data.api_base === '' ? null : parsed.data.api_base
    };

    return NextResponse.json(await updateWorkspaceLlmSettings(workspaceId, payload));
  } catch (error) {
    return jsonError(error, 'Unable to save model settings');
  }
}
