import { NextResponse } from 'next/server';

import { ApiError, readErrorMessage } from '@/lib/api-error';
import { joinBackendPath } from '@/lib/backend-url';
import { getAccessToken } from '@/lib/auth-token';

type BackendRequestInit = Omit<RequestInit, 'body'> & {
  body?: BodyInit | null;
  json?: unknown;
};

export async function backendFetch(path: string, init: BackendRequestInit = {}) {
  const token = await getAccessToken();
  const headers = new Headers(init.headers);
  if (token) headers.set('Authorization', `Bearer ${token}`);
  if (init.json !== undefined) {
    headers.set('Content-Type', 'application/json');
  }

  const response = await fetch(joinBackendPath(path), {
    ...init,
    headers,
    body: init.json !== undefined ? JSON.stringify(init.json) : init.body,
    cache: 'no-store'
  });

  return response;
}

export async function backendJson<T>(path: string, init: BackendRequestInit = {}): Promise<T> {
  const response = await backendFetch(path, init);
  if (response.status === 204) {
    return undefined as T;
  }

  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(
      readErrorMessage(payload, `Request failed (${response.status})`),
      response.status,
      typeof payload === 'object' && payload && 'code' in payload
        ? String((payload as { code?: unknown }).code ?? '')
        : undefined
    );
  }
  return payload as T;
}

export function jsonError(error: unknown, fallback = 'Unexpected error') {
  if (error instanceof ApiError) {
    return NextResponse.json({ detail: error.message, code: error.code }, { status: error.status });
  }
  return NextResponse.json({ detail: fallback }, { status: 500 });
}
