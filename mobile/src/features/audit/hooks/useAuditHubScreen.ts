import { ROUTES } from '@/config/routes';
import { type HubLink, useHubSections } from '@/hooks/useHubSections';

const LINKS: readonly HubLink[] = [
  {
    key: 'events',
    title: 'audit.events.title',
    route: ROUTES.auditEvents,
    icon: 'history',
    permissions: ['audit.view'],
  },
  {
    key: 'logins',
    title: 'audit.logins.title',
    route: ROUTES.loginHistory,
    icon: 'login',
    permissions: ['audit.login_history.view'],
  },
  {
    key: 'security',
    title: 'audit.security.title',
    route: ROUTES.securityEvents,
    icon: 'shield-alert-outline',
    permissions: ['audit.security_events.view'],
  },
];

/** The audit trail's sections, each behind its own grant (PERMISSIONS §4.4). */
export function useAuditHubScreen() {
  return useHubSections(LINKS);
}
