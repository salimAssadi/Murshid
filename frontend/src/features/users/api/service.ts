import { apiClient, toSearchParams } from '@/lib/api-client';
import type {
  AddMemberPayload,
  UpdateMemberPayload,
  User,
  UserFilters,
  UsersResponse
} from './types';

export async function getUsers(filters: UserFilters): Promise<UsersResponse> {
  return apiClient<UsersResponse>(`/users?${toSearchParams(filters)}`);
}

export async function createUser(data: AddMemberPayload) {
  return apiClient<User>('/users', { method: 'POST', body: JSON.stringify(data) });
}

export async function updateUser(id: number, data: UpdateMemberPayload) {
  return apiClient<User>(`/users/${id}`, { method: 'PUT', body: JSON.stringify(data) });
}

export async function deleteUser(id: number) {
  return apiClient<void>(`/users/${id}`, { method: 'DELETE' });
}
