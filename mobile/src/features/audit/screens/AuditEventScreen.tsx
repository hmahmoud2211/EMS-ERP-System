import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  AppCard,
  AppText,
  DetailRow,
  QueryState,
  ScreenContainer,
} from '@/components';

import type { ValueRow } from '../utils/auditValues';
import { useAuditEventScreen } from '../hooks/useAuditEventScreen';

/** One event: who did what and when, then what changed, as recorded and redacted. */
export function AuditEventScreen() {
  const { t } = useTranslation();
  const screen = useAuditEventScreen();
  const { event } = screen;
  const title = t('audit.event.title');
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  if (!event) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={screen.query} />
      </ScreenContainer>
    );
  }
  const values = (rows: ValueRow[]) =>
    rows.length === 0 ? (
      <AppText tone="secondary">{t('audit.event.nothing')}</AppText>
    ) : (
      rows.map((row) => <DetailRow key={row.key} label={row.label} value={row.value} ltr />)
    );
  return (
    <ScreenContainer scroll title={title}>
      <AppCard>
        <DetailRow label={t('audit.event.action')} value={event.action} ltr />
        <DetailRow label={t('audit.event.occurred')} value={event.occurred} />
        <DetailRow label={t('audit.event.actor')} value={event.actor} />
        <DetailRow label={t('audit.event.account')} value={event.account} ltr />
        <DetailRow label={t('audit.event.entity')} value={event.entity} ltr />
        <DetailRow label={t('audit.event.entityId')} value={event.entityId} ltr />
      </AppCard>
      <AppCard title={t('audit.event.changes')}>{values(event.changes)}</AppCard>
      <AppCard title={t('audit.event.details')}>{values(event.details)}</AppCard>
      <AppCard>
        <DetailRow label={t('audit.event.request')} value={event.request} ltr />
        <DetailRow label={t('audit.event.ip')} value={event.ip} ltr />
        <DetailRow label={t('audit.event.device')} value={event.device} ltr />
        <DetailRow label={t('audit.event.position')} value={event.position} />
      </AppCard>
    </ScreenContainer>
  );
}
