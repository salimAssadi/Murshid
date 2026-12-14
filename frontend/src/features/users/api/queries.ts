import { mutationOptions, queryOptions } from '@tanstack/react-query';
import { createUser, deleteUser, getUsers, updateUser } from './service';
import type { AddMemberPayload, UpdateMemberPayload, User, UserFilters } from './types';

export type { User };

export const userQueries = {
  all: () => ['users'] as const,
  list: (workspaceId: number, filters: UserFilters) =>
    queryOptions({
      queryKey: [...userQueries.all(), workspaceId, 'list', filters] as const,
      queryFn: () => getUsers(filters)
    })
};

export const userMutations = {
  create: () =>
    mutationOptions({
      mutationFn: (data: AddMemberPayload) => createUser(data)
    }),
  update: () =>
    mutationOptions({
      mutationFn: ({ id, values }: { id: number; values: UpdateMemberPayload }) =>
        updateUser(id, values)
    }),
  delete: () =>
    mutationOptions({
      mutationFn: (id: number) => deleteUser(id)
    })
};
