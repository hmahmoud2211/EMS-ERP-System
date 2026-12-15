import { useQuery } from '@tanstack/react-query';

import { createQueryKeys, resourceQueries } from '@/api';

import {
  notificationPreferencesApi,
  notificationsApi,
  notificationTypesApi,
} from '../api/notificationsApi';

export const notifications = resourceQueries('notifications', notificationsApi);
export const notificationKeys = notifications.keys;
export const preferenceKeys = createQueryKeys('notification-preferences');
export const notificationTypeKeys = createQueryKeys('notification-types');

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

export function useNotificationTypesQuery(enabled: boolean) {
  return useQuery({
    queryKey: notificationTypeKeys.all,
    queryFn: ({ signal }) => notificationTypesApi.list(signal),
    enabled,
  });
}
