import type { AppIconName } from '@/components';

/**
 * The tabs built so far (D-027, DESIGN_SYSTEM §10). Requests and Notifications join in Phase 2
 * with their screens: a tab is never a placeholder.
 */
export const TABS = [
  { name: 'home', titleKey: 'nav.tabs.home', icon: 'home-variant-outline' },
  { name: 'work', titleKey: 'nav.tabs.work', icon: 'view-grid-outline' },
  { name: 'more', titleKey: 'nav.tabs.more', icon: 'dots-horizontal' },
] as const satisfies readonly { name: string; titleKey: string; icon: AppIconName }[];

export type TabName = (typeof TABS)[number]['name'];
