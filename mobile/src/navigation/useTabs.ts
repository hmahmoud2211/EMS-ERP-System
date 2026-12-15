import { useTranslation } from 'react-i18next';

import { usePendingApprovalsQuery } from '@/features/approvals';
import { useUnreadNotificationsQuery } from '@/features/notifications';
import { useFormatters } from '@/localization';
import { useAccessibleModules, usePermissions } from '@/permissions';

import { type TabName, TABS } from './tabs';

const MOST = 99;

/**
 * The tab bar's tabs: Home and More always, Work when the user can open a module there, and a
 * module's own tab when they can open it, with how many things wait in it.
 */
export function useTabs() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const work = useAccessibleModules('work');
  const own = new Set(useAccessibleModules('tab').map((entry) => entry.id));
  const decides = own.has('approvals') && can('approvals.tasks.act');
  const waiting: Partial<Record<TabName, number>> = {
    requests: usePendingApprovalsQuery(decides).data,
    notifications: useUnreadNotificationsQuery(own.has('notifications')).data,
  };
  return TABS.map((tab) => {
    const title = t(tab.titleKey);
    const count = waiting[tab.name] ?? 0;
    return {
      name: tab.name,
      icon: tab.icon,
      title,
      hidden: 'module' in tab ? !own.has(tab.module) : tab.name === 'work' && work.length === 0,
      badge:
        count > MOST ? `${format.number(MOST)}+` : count > 0 ? format.number(count) : undefined,
      label: count > 0 ? t('nav.badgeLabel', { label: title, count: format.number(count) }) : title,
    };
  });
}
