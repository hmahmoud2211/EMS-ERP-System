import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { useToast } from '@/components';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { appLinkRoute } from '@/navigation/appLinks';

import { type NotificationRead, notificationsApi } from '../api/notificationsApi';
import { notificationKeys } from './useNotificationQueries';

/** Opens what a notification is about, where this app has a screen for it, and marks it as read. */
export function useOpenNotification() {
  const { t } = useTranslation();
  const toast = useToast();
  const read = useStepUpMutation(
    (id: string, headers) => notificationsApi.act(id, 'read', {}, headers),
    [notificationKeys.all],
  );
  return (notification: NotificationRead) => {
    if (notification.read_at === null) {
      read.mutate(notification.id, { onError: (error) => toast(apiErrorMessage(error, t)) });
    }
    const route = appLinkRoute(notification.link);
    if (route) router.push(route);
  };
}
