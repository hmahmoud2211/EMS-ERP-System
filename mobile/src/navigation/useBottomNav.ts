import { router, usePathname } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { NavItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useFormatters } from '@/localization';
import { haptics } from '@/utils/haptics';

import { type TabModel, type TabName, TABS } from './tabs';

const MOST = 99;
const ACTIVITY: readonly TabName[] = ['notifications', 'requests'];
// Whichever of its lists it opens.
const ACTIVITY_ICON = 'bell-outline';

/** The tab on screen, or the one under a screen pushed above it. */
function useActiveTab(): TabName {
  const pathname = usePathname();
  const here = TABS.find(({ name }) => pathname === ROUTES[name])?.name;
  const [last, setLast] = useState<TabName>(here ?? 'home');
  if (here !== undefined && here !== last) setLast(here);
  return here ?? last;
}

/**
 * The navigation's destinations (D-116): Home, Modules, Activity, and Profile, as far as the user
 * can open them. Activity opens the list it was left on, and counts what waits in both.
 */
export function useBottomNav(tabs: readonly TabModel[]): NavItem[] {
  const { t } = useTranslation();
  const format = useFormatters();
  const active = useActiveTab();
  const [activity, setActivity] = useState<TabName>('notifications');
  if (ACTIVITY.includes(active) && active !== activity) setActivity(active);

  const item = (parts: readonly TabModel[], goal: TabModel, title: string): NavItem => {
    const count = parts.reduce((sum, part) => sum + part.waiting, 0);
    const selected = parts.some((part) => part.name === active);
    const waits = format.number(count);
    return {
      key: goal.name,
      title,
      icon: goal.icon,
      selected,
      badge: count > MOST ? `${format.number(MOST)}+` : count > 0 ? waits : undefined,
      accessibilityLabel: count > 0 ? t('nav.badgeLabel', { label: title, count: waits }) : title,
      onPress: () => {
        if (selected) return;
        haptics.select();
        router.navigate(ROUTES[goal.name]);
      },
    };
  };
  const open = tabs.filter((tab) => !tab.hidden);
  const lists = open.filter((tab) => ACTIVITY.includes(tab.name));
  const single = (name: TabName) =>
    open.filter((tab) => tab.name === name).map((tab) => item([tab], tab, tab.title));
  const goal = lists.find((tab) => tab.name === activity) ?? lists[0];
  return [
    ...single('home'),
    ...single('work'),
    ...(goal ? [item(lists, { ...goal, icon: ACTIVITY_ICON }, t('nav.tabs.activity'))] : []),
    ...single('more'),
  ];
}
