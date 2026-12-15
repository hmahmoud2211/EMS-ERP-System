import { useQuery } from '@tanstack/react-query';

import { createQueryKeys, useInfiniteListQuery } from '@/api';
import type { RecordSource } from '@/components';

import { type UserListItem, usersApi } from '../api/usersApi';

export const userKeys = createQueryKeys('users');

/** The accounts the user may see, searched by name or email. */
export function useUsersQuery(term: string, enabled: boolean) {
  return useInfiniteListQuery({
    queryKey: userKeys.list({ term }),
    fetchPage: (request) => usersApi.list(term, request),
    enabled,
  });
}

export function useUserQuery(id: string, enabled = true) {
  return useQuery({
    queryKey: userKeys.detail(id),
    queryFn: ({ signal }) => usersApi.get(id, signal),
    enabled,
  });
}

/** Accounts to pick from, such as an employee's login (`RecordPicker`). */
export const USER_SOURCE: RecordSource<UserListItem> = {
  queryKey: (term) => userKeys.list({ term, picker: true }),
  fetchPage: (term, request) => usersApi.list(term, request),
  toOption: (user) => ({ id: user.id, label: user.display_name, description: user.email }),
};
