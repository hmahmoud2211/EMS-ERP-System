import { ROUTES } from '@/config/routes';
import { type HubLink, useHubSections } from '@/hooks/useHubSections';

// Reading any setting needs `settings.view`; changing each needs its own grant (PERMISSIONS §4.1).
const LINKS: readonly HubLink[] = [
  {
    key: 'modules',
    title: 'settings.modules.title',
    route: ROUTES.moduleSettings,
    icon: 'puzzle-outline',
    permissions: ['settings.view'],
  },
  {
    key: 'flags',
    title: 'settings.flags.title',
    route: ROUTES.featureFlags,
    icon: 'flag-outline',
    permissions: ['settings.view'],
  },
  {
    key: 'policy',
    title: 'settings.policy.title',
    route: ROUTES.passwordPolicy,
    icon: 'form-textbox-password',
    permissions: ['settings.view'],
  },
  {
    key: 'branding',
    title: 'settings.branding.title',
    route: ROUTES.branding,
    icon: 'palette-outline',
    permissions: ['settings.view'],
  },
  {
    key: 'categories',
    title: 'documents.categories.title',
    route: ROUTES.documentCategories,
    icon: 'tag-outline',
    permissions: ['documents.retention.manage'],
    module: 'documents',
  },
  {
    key: 'retention',
    title: 'documents.retention.title',
    route: ROUTES.retentionPolicies,
    icon: 'clock-outline',
    permissions: ['documents.retention.manage'],
    module: 'documents',
  },
  {
    key: 'calendars',
    title: 'calendar.workCalendars.title',
    route: ROUTES.workCalendars,
    icon: 'calendar-week-outline',
    permissions: ['calendar.work_calendars.manage', 'calendar.holidays.manage'],
    module: 'calendar',
  },
];

/** The organization's settings, for a user who may read them. */
export function useSettingsHubScreen() {
  return useHubSections(LINKS);
}
