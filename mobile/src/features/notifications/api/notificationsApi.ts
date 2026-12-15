import { apiClient, resourceApi, type Schema } from '@/api';

export type NotificationRead = Schema<'NotificationRead'>;
export type TypePreferences = Schema<'TypePreferences'>;
export type NotificationChannel = Schema<'Channel'>;
export type PreferenceChange = Schema<'PreferenceChange'>;
export type TypeSetting = Schema<'TypeSettingRead'>;
export type TypeSettingChange = Schema<'TypeSettingWrite'>;

type Headers = Record<string, string>;

/** One's own notifications in the active organization, the latest first (D-091). Used only
 * through this feature's hooks (Rule §8). */
export const notificationsApi = {
  ...resourceApi<NotificationRead, NotificationRead, never, never>('/notifications'),
  async unreadCount(signal?: AbortSignal): Promise<number> {
    const url = '/notifications/unread-count';
    const { data } = await apiClient.get<Schema<'UnreadCount'>>(url, { signal });
    return data.unread;
  },
  async readAll(headers: Headers): Promise<void> {
    await apiClient.post('/notifications/actions/read-all', undefined, { headers });
  },
};

/** Which kinds reach the user by email and push, as well as in the app. */
export const notificationPreferencesApi = {
  async list(signal?: AbortSignal): Promise<TypePreferences[]> {
    const url = '/me/notification-preferences';
    const { data } = await apiClient.get<TypePreferences[]>(url, { signal });
    return data;
  },
  async change(changes: PreferenceChange[]): Promise<TypePreferences[]> {
    const url = '/me/notification-preferences';
    const { data } = await apiClient.put<TypePreferences[]>(url, { changes });
    return data;
  },
};

/** Which kinds the organization sends, and how (`notifications.types.manage`). */
export const notificationTypesApi = {
  async list(signal?: AbortSignal): Promise<TypeSetting[]> {
    const { data } = await apiClient.get<TypeSetting[]>('/notification-types', { signal });
    return data;
  },
  async change(typeCode: string, body: TypeSettingChange): Promise<TypeSetting> {
    const url = `/notification-types/${encodeURIComponent(typeCode)}`;
    const { data } = await apiClient.put<TypeSetting>(url, body);
    return data;
  },
};
