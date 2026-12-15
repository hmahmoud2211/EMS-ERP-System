import { apiClient, listRequest, type ListResponse, type PageRequest, type Schema } from '@/api';

export type UserListItem = Schema<'UserListItem'>;
export type UserRead = Schema<'UserRead'>;
export type UserCreate = Schema<'UserCreate'>;
export type UserUpdate = Schema<'UserUpdate'>;

/** The actions that take only the record's version (`ActionRequest`). */
export type UserAction = 'reactivate' | 'unlock' | 'reset-mfa';

const userPath = (id: string) => `/users/${encodeURIComponent(id)}`;

/**
 * Accounts, as administrators manage them (PERMISSIONS §2). The API decides whose accounts the
 * caller reaches; changes run through step-up in the feature's hooks (Rule §8).
 */
export const usersApi = {
  async list(term: string, request: PageRequest): Promise<ListResponse<UserListItem>> {
    const config = listRequest(term, request);
    const { data } = await apiClient.get<ListResponse<UserListItem>>('/users', config);
    return data;
  },
  async get(id: string, signal?: AbortSignal): Promise<UserRead> {
    const { data } = await apiClient.get<UserRead>(userPath(id), { signal });
    return data;
  },
  async create(body: UserCreate): Promise<UserRead> {
    const { data } = await apiClient.post<UserRead>('/users', body);
    return data;
  },
  async update(id: string, body: UserUpdate): Promise<UserRead> {
    const { data } = await apiClient.patch<UserRead>(userPath(id), body);
    return data;
  },
  async suspend(id: string, version: number, reason: string): Promise<UserRead> {
    const body = { version, reason };
    const { data } = await apiClient.post<UserRead>(`${userPath(id)}/actions/suspend`, body);
    return data;
  },
  async act(id: string, action: UserAction, version: number): Promise<UserRead> {
    const url = `${userPath(id)}/actions/${action}`;
    const { data } = await apiClient.post<UserRead>(url, { version });
    return data;
  },
  async revokeSessions(id: string): Promise<void> {
    await apiClient.post(`${userPath(id)}/actions/revoke-sessions`);
  },
};
