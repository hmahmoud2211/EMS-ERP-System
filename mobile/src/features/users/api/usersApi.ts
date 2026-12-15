import { apiClient, resourceApi, type Schema } from '@/api';

export type UserListItem = Schema<'UserListItem'>;
export type UserRead = Schema<'UserRead'>;
export type UserCreate = Schema<'UserCreate'>;
export type UserUpdate = Schema<'UserUpdate'>;

/** The actions that take only the record's version (`ActionRequest`); `act` sends them. */
export type UserAction = 'reactivate' | 'unlock' | 'reset-mfa';

const userPath = (id: string) => `/users/${encodeURIComponent(id)}`;

/**
 * Accounts, as administrators manage them (PERMISSIONS §2). The API decides whose accounts the
 * caller reaches; changes run through step-up in the feature's hooks (Rule §8).
 */
export const usersApi = {
  ...resourceApi<UserListItem, UserRead, UserCreate, UserUpdate>('/users', 'display_name'),
  async suspend(id: string, version: number, reason: string): Promise<UserRead> {
    const body = { version, reason };
    const { data } = await apiClient.post<UserRead>(`${userPath(id)}/actions/suspend`, body);
    return data;
  },
  async revokeSessions(id: string): Promise<void> {
    await apiClient.post(`${userPath(id)}/actions/revoke-sessions`);
  },
};
