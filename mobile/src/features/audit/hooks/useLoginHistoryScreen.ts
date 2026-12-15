import { useTranslation } from 'react-i18next';

import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import type { LoginEventRead } from '../api/auditApi';
import { loginEvents } from './useAuditQueries';

/** Sign-ins, failures, and sign-outs, newest first (`audit.login_history.view`). */
export function useLoginHistoryScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const allowed = can('audit.login_history.view');
  return {
    allowed,
    query: loginEvents.useList('', allowed),
    row: (event: LoginEventRead) => ({
      title: t(`audit.logins.types.${event.event_type}`),
      // The identifier comes masked (SECURITY §3): "d***@example.test".
      subtitle: [event.identifier_masked, event.ip_address, format.dateTime(event.occurred_at)]
        .filter(Boolean)
        .join(' · '),
      failed: event.event_type.endsWith('failure') || event.event_type === 'locked',
    }),
  };
}
