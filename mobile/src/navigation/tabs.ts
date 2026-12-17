import { createContext, use } from 'react';

import type { AppIconName } from '@/components';

interface Tab {
  name: string;
  titleKey: string;
  icon: AppIconName;
  /** The module the tab belongs to: it shows only while the user can open it. */
  module?: string;
}

/**
 * The routes of the tabs (D-027, D-116, DESIGN_SYSTEM §10). One joins with its module's first
 * screen: a tab is never a placeholder. The navigation shows Requests and Notifications as one
 * destination, Activity.
 */
export const TABS = [
  { name: 'home', titleKey: 'nav.tabs.home', icon: 'home-variant-outline' },
  { name: 'work', titleKey: 'nav.tabs.work', icon: 'view-grid-outline' },
  {
    name: 'notifications',
    titleKey: 'nav.tabs.notifications',
    icon: 'bell-outline',
    module: 'notifications',
  },
  {
    name: 'requests',
    titleKey: 'nav.tabs.requests',
    icon: 'clipboard-text-outline',
    module: 'approvals',
  },
  { name: 'more', titleKey: 'nav.tabs.more', icon: 'account-outline' },
] as const satisfies readonly Tab[];

export type TabName = (typeof TABS)[number]['name'];

/** A tab as this user has it. */
export interface TabModel {
  name: TabName;
  icon: AppIconName;
  /** Translated. */
  title: string;
  /** The user can't open it. */
  hidden: boolean;
  /** How many things wait in it. */
  waiting: number;
}

/** The tabs, for a screen inside one, such as Activity's two lists. The layout provides them. */
export const TabsContext = createContext<readonly TabModel[]>([]);
export const useTabModels = () => use(TabsContext);
