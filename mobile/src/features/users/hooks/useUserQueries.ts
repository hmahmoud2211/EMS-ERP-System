import { resourceQueries } from '@/api';

import { type UserListItem, usersApi } from '../api/usersApi';

const users = resourceQueries<UserListItem, Awaited<ReturnType<typeof usersApi.get>>>(
  'users',
  usersApi,
  { counted: true },
);

export const userKeys = users.keys;

/** The accounts the user may see, searched by name or email. */
export function useUsersQuery(term: string, enabled: boolean) {
  return users.useList(term, enabled);
}

export function useUserQuery(id: string, enabled = true) {
  return users.useOne(id, enabled);
}

/** Accounts to pick from, such as an employee's login (`RecordPicker`). */
export const USER_SOURCE = users.source((user) => ({
  id: user.id,
  label: user.display_name,
  description: user.email,
}));
