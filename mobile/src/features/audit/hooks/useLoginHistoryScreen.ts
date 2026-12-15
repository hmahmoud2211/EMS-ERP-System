import { useTranslation } from 'react-i18next';

import type { AppIconName } from '@/components';
import { joinDetails, useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import type { LoginEventRead } from '../api/auditApi';
import { loginEvents } from './useAuditQueries';

// What went wrong is marked as an alert; a sign-out has its own icon.
const ALERTS: ReadonlySet<LoginEventRead['event_type']> = new Set([
  'login_failure',
  'mfa_failure',
  'locked',
  'token_reuse',
]);

function iconOf(type: LoginEventRead['event_type']): AppIconName {
  if (ALERTS.has(type)) return 'alert-circle-outline';
  return type === 'logout' ? 'logout' : 'login';
}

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
      subtitle: joinDetails([
        event.identifier_masked,
        event.ip_address,
        format.dateTime(event.occurred_at),
      ]),
      icon: iconOf(event.event_type),
    }),
  };
}
