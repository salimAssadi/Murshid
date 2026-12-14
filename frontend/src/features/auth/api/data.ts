import 'server-only';

import { backendJson } from '@/lib/server-api';
import type { TokenResponse, User } from '@/types/murshid';
import type { LoginPayload, RegisterPayload } from './types';

export function loginWithPassword(payload: LoginPayload) {
  return backendJson<TokenResponse>('/auth/login', {
    method: 'POST',
    json: payload
  });
}

export function registerAccount(payload: RegisterPayload) {
  return backendJson<TokenResponse>('/auth/register', {
    method: 'POST',
    json: payload
  });
}

export function getCurrentUser() {
  return backendJson<User>('/auth/me');
}
