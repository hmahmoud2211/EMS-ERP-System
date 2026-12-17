import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { usePendingApprovalsQuery } from '@/features/approvals';
import { useUnreadNotificationsQuery } from '@/features/notifications';
import { useAccessibleModules, usePermissions } from '@/permissions';

import { type TabModel, TABS } from './tabs';

/**
 * The tabs: Home and Profile always, Modules when the user can open any, and a module's own tab
 * when they can open it, with how many things wait in it.
 */
export function useTabs(): TabModel[] {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const placed = [
    useAccessibleModules('work'),
    useAccessibleModules('more'),
    useAccessibleModules('admin'),
  ].some((modules) => modules.length > 0);
  const tabModules = useAccessibleModules('tab');
  const notifies = tabModules.some(({ id }) => id === 'notifications');
  const approves = tabModules.some(({ id }) => id === 'approvals');
  const requests = usePendingApprovalsQuery(approves && can('approvals.tasks.act')).data ?? 0;
  const notifications = useUnreadNotificationsQuery(notifies).data ?? 0;
  return useMemo(() => {
    const shown = {
      home: true,
      work: placed,
      notifications: notifies,
      requests: approves,
      more: true,
    };
    const waiting = { home: 0, work: 0, notifications, requests, more: 0 };
    return TABS.map(({ name, icon, titleKey }) => ({
      name,
      icon,
      title: t(titleKey),
      hidden: !shown[name],
      waiting: waiting[name],
    }));
  }, [t, placed, notifies, approves, requests, notifications]);
}
