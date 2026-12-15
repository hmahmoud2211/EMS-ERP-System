import { ROUTES } from '@/config/routes';
import { type HubLink, useHubSections } from '@/hooks/useHubSections';

/**
 * Every setting of the organization. Reading one needs `settings.view` or its own grant, and so
 * does changing it (PERMISSIONS §4.1). The `settings` module opens for any of these grants
 * (`config/modules`; a test keeps the two in step).
 */
export const SETTINGS_LINKS: readonly HubLink[] = [
  {
    key: 'modules',
    group: 'settings.hub.general',
    title: 'settings.modules.title',
    route: ROUTES.moduleSettings,
    icon: 'puzzle-outline',
    permissions: ['settings.view'],
  },
  {
    key: 'flags',
    group: 'settings.hub.general',
    title: 'settings.flags.title',
    route: ROUTES.featureFlags,
    icon: 'flag-outline',
    permissions: ['settings.view'],
  },
  {
    key: 'policy',
    group: 'settings.hub.general',
    title: 'settings.policy.title',
    route: ROUTES.passwordPolicy,
    icon: 'form-textbox-password',
    permissions: ['settings.view'],
  },
  {
    key: 'branding',
    group: 'settings.hub.general',
    title: 'settings.branding.title',
    route: ROUTES.branding,
    icon: 'palette-outline',
    permissions: ['settings.view'],
  },
  {
    key: 'currencies',
    group: 'settings.hub.general',
    title: 'settings.currencies.title',
    route: ROUTES.currencies,
    icon: 'cash-multiple',
    permissions: ['settings.currencies.manage'],
  },
  {
    key: 'calendars',
    group: 'settings.hub.general',
    title: 'calendar.workCalendars.title',
    route: ROUTES.workCalendars,
    icon: 'calendar-week-outline',
    permissions: ['calendar.work_calendars.manage', 'calendar.holidays.manage'],
    module: 'calendar',
  },
  {
    key: 'notifications',
    group: 'settings.hub.general',
    title: 'notifications.types.title',
    route: ROUTES.notificationTypes,
    icon: 'bell-cog-outline',
    permissions: ['notifications.types.manage'],
    module: 'notifications',
  },
  {
    key: 'sequences',
    group: 'settings.hub.documents',
    title: 'settings.sequences.title',
    route: ROUTES.documentSequences,
    icon: 'numeric',
    permissions: ['settings.view'],
  },
  {
    key: 'categories',
    group: 'settings.hub.documents',
    title: 'documents.categories.title',
    route: ROUTES.documentCategories,
    icon: 'tag-outline',
    permissions: ['documents.retention.manage'],
    module: 'documents',
  },
  {
    key: 'retention',
    group: 'settings.hub.documents',
    title: 'documents.retention.title',
    route: ROUTES.retentionPolicies,
    icon: 'clock-outline',
    permissions: ['documents.retention.manage'],
    module: 'documents',
  },
];

/** The organization's settings the user may open, under their headings. */
export function useSettingsHubScreen() {
  return useHubSections(SETTINGS_LINKS);
}
