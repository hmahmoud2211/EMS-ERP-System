import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { type AppTab, useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useFormatters } from '@/localization';

import { notificationsApi } from '../api/notificationsApi';
import {
  notificationKeys,
  notifications,
  useUnreadNotificationsQuery,
} from './useNotificationQueries';
import { useOpenNotification } from './useOpenNotification';

type View = 'unread' | 'all';

/** The user's notifications: what is new, or everything; each opens what it is about. */
export function useNotificationsScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const format = useFormatters();
  const [view, setView] = useState<View>('unread');
  const unread = useUnreadNotificationsQuery(true).data ?? 0;
  const query = notifications.useList('', true, view === 'unread' ? { read_at__isnull: true } : {});
  const failed = (error: unknown) => toast(apiErrorMessage(error, t));
  const { open, markRead } = useOpenNotification();
  const readAll = useStepUpMutation(
    (_: 'all', headers) => notificationsApi.readAll(headers),
    [notificationKeys.all],
  );
  const tabs: AppTab<View>[] = [
    {
      value: 'unread',
      label: t('notifications.unread'),
      badge: unread > 0 ? format.number(unread) : undefined,
    },
    { value: 'all', label: t('notifications.all') },
  ];
  return {
    tabs,
    view,
    setView,
    query,
    open,
    markRead,
    readAll: unread > 0 ? () => readAll.mutate('all', { onError: failed }) : null,
    openPreferences: () => router.push(ROUTES.notificationPreferences),
  };
}
