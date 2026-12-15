import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { changeRows, valueRows } from '../utils/auditValues';
import { auditEvents } from './useAuditQueries';

/** One audit event (`audit.view`): who did what, when, and the redacted changes. */
export function useAuditEventScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const { eventId = '' } = useLocalSearchParams<{ eventId: string }>();
  const allowed = can('audit.view');
  const query = auditEvents.useOne(eventId, allowed);
  const event = query.data;
  return {
    allowed,
    query,
    event: event && {
      action: event.action,
      occurred: format.dateTime(event.occurred_at),
      actor: t(`audit.event.actorTypes.${event.actor_type}`),
      account: event.actor_user_id,
      entity: event.entity_type,
      entityId: event.entity_id,
      request: event.request_id,
      ip: event.ip_address,
      device: event.user_agent,
      changes: changeRows(event.changes),
      details: valueRows(event.details),
      position: format.number(event.chain_seq),
    },
  };
}
