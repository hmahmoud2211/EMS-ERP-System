import type { AppIconName } from '@/components';

interface Tab {
  name: string;
  titleKey: string;
  icon: AppIconName;
  /** The module the tab belongs to: it shows only while the user can open it. */
  module?: string;
}

/**
 * The tabs built so far (D-027, DESIGN_SYSTEM §10). One joins with its module's first screen: a
 * tab is never a placeholder.
 */
export const TABS = [
  { name: 'home', titleKey: 'nav.tabs.home', icon: 'home-variant-outline' },
  { name: 'work', titleKey: 'nav.tabs.work', icon: 'view-grid-outline' },
  {
    name: 'requests',
    titleKey: 'nav.tabs.requests',
    icon: 'clipboard-text-outline',
    module: 'approvals',
  },
  {
    name: 'notifications',
    titleKey: 'nav.tabs.notifications',
    icon: 'bell-outline',
    module: 'notifications',
  },
  { name: 'more', titleKey: 'nav.tabs.more', icon: 'dots-horizontal' },
] as const satisfies readonly Tab[];

export type TabName = (typeof TABS)[number]['name'];
