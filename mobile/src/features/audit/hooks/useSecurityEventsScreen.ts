import { useTranslation } from 'react-i18next';

import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import type { SecurityEventRead } from '../api/auditApi';
import { securityEvents } from './useAuditQueries';

/** Security alerts, newest first (`audit.security_events.view`). */
export function useSecurityEventsScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const allowed = can('audit.security_events.view');
  return {
    allowed,
    query: securityEvents.useList('', allowed),
    row: (event: SecurityEventRead) => {
      const title = t(`audit.security.types.${event.event_type}`);
      const subtitle = [event.ip_address, format.dateTime(event.occurred_at)]
        .filter(Boolean)
        .join(' · ');
      const severity = t(`audit.security.severity.${event.severity}`);
      return {
        title,
        subtitle,
        severity: event.severity,
        label: [title, subtitle, severity].join(', '),
      };
    },
  };
}
