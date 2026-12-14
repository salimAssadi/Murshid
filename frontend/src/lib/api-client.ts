import { ApiError, readErrorMessage } from '@/lib/api-error';

const BASE_URL = '/api';

function isCredentialAttempt(endpoint: string) {
  return endpoint.startsWith('/auth/login') || endpoint.startsWith('/auth/register');
}

export async function apiClient<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const headers = new Headers(options?.headers);
  const isFormData = typeof FormData !== 'undefined' && options?.body instanceof FormData;
  if (!isFormData && !headers.has('Content-Type') && options?.body) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers,
    credentials: 'same-origin'
  });

  if (res.status === 204) {
    return undefined as T;
  }

  const payload = await res.json().catch(() => null);
  if (!res.ok) {
    if (res.status === 401 && typeof window !== 'undefined' && !isCredentialAttempt(endpoint)) {
      window.location.assign('/auth/sign-in');
    }
    throw new ApiError(readErrorMessage(payload, `API error: ${res.status}`), res.status);
  }

  return payload as T;
}

export function toSearchParams(filters: Record<string, string | number | undefined>) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== '') params.set(key, String(value));
  }
  return params.toString();
}
