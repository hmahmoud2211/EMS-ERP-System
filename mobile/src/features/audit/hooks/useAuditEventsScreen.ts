import { useMutation } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { type AuditEventListItem, auditEventsApi, type ChainVerification } from '../api/auditApi';
import { auditEvents } from './useAuditQueries';

// Verifying the chain needs an organization-wide grant; `all` checks every chain.
const WIDE = new Set(['organization', 'all']);

/** The audit log (`audit.view`), newest first, and checking that no event was changed. */
export function useAuditEventsScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const toast = useToast();
  const { can, scopeOf } = usePermissions();
  const allowed = can('audit.view');
  const query = auditEvents.useList('', allowed);
  const verify = useMutation({
    mutationFn: () => auditEventsApi.verifyChain(),
    onError: (error) => toast(apiErrorMessage(error, t)),
  });
  const notice = (result: ChainVerification) => {
    if (result.intact) {
      const events = result.chains.reduce((sum, chain) => sum + chain.events, 0);
      return {
        tone: 'info' as const,
        title: t('audit.chain.intact'),
        message: t('audit.chain.intactMessage', {
          events: format.number(events),
          chains: format.number(result.chains.length),
        }),
      };
    }
    const position = result.chains.find((chain) => !chain.intact)?.broken_at ?? 0;
    return {
      tone: 'warning' as const,
      title: t('audit.chain.broken'),
      message: t('audit.chain.brokenMessage', { position: format.number(position) }),
    };
  };
  return {
    allowed,
    query,
    row: (event: AuditEventListItem) => ({
      title: event.action,
      subtitle: [
        t(`audit.event.actorTypes.${event.actor_type}`),
        event.entity_type,
        format.dateTime(event.occurred_at),
      ]
        .filter(Boolean)
        .join(' · '),
      open: () => router.push({ pathname: ROUTES.auditEvent, params: { eventId: event.id } }),
    }),
    verify: WIDE.has(scopeOf('audit.view') ?? '')
      ? {
          run: () => verify.mutate(),
          running: verify.isPending,
          result: verify.data ? notice(verify.data) : null,
        }
      : null,
  };
}
