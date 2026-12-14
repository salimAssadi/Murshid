import { apiClient } from '@/lib/api-client';
import type { AuthResponse, LoginPayload, RegisterPayload } from './types';

export function login(payload: LoginPayload) {
  return apiClient<AuthResponse>('/auth/login', {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export function register(payload: RegisterPayload) {
  return apiClient<AuthResponse>('/auth/register', {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export function logout() {
  return apiClient<{ ok: boolean }>('/auth/logout', { method: 'POST' });
}
