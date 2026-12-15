import { useQuery } from '@tanstack/react-query';

import { createQueryKeys, resourceQueries } from '@/api';

import { notificationPreferencesApi, notificationsApi } from '../api/notificationsApi';

export const notifications = resourceQueries('notifications', notificationsApi);
export const notificationKeys = notifications.keys;
export const preferenceKeys = createQueryKeys('notification-preferences');

/** How many notifications the user hasn't read, for the tab's badge. */
export function useUnreadNotificationsQuery(enabled: boolean) {
  return useQuery({
    queryKey: [...notificationKeys.all, 'unread-count'],
    queryFn: ({ signal }) => notificationsApi.unreadCount(signal),
    enabled,
  });
}

export function useNotificationPreferencesQuery() {
  return useQuery({
    queryKey: preferenceKeys.all,
    queryFn: ({ signal }) => notificationPreferencesApi.list(signal),
  });
}
