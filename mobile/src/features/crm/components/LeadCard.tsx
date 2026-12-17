import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';
import { joinDetails, useFormatters } from '@/localization';

import type { LeadRead } from '../api/crmApi';
import { useCrmText } from '../hooks/useCrmText';
import { ReachList } from './ReachList';

/** What a lead is about, who it is, and why it went no further. */
export function LeadCard({ lead }: { lead: LeadRead }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useCrmText();
  return (
    <>
      <AppCard>
        <AppText variant="title" accessibilityRole="header">
          {lead.subject}
        </AppText>
        <LifecycleBadge status={lead.status} />
        {lead.disqualified_reason ? <AppText>{lead.disqualified_reason}</AppText> : null}
        <DetailRow label={t('crm.fields.number')} value={lead.number} ltr />
        {lead.company_name && (
          <DetailRow label={t('crm.leads.fields.company')} value={lead.company_name} />
        )}
        {lead.contact_name && (
          <DetailRow
            label={t('crm.leads.fields.person')}
            value={joinDetails([lead.contact_name, lead.job_title])}
          />
        )}
        {lead.city && <DetailRow label={t('crm.customers.fields.city')} value={lead.city} />}
        <DetailRow label={t('crm.leads.fields.source')} value={text.named(lead.source)} />
        <DetailRow label={t('crm.fields.value')} value={text.money(lead.value)} />
        <DetailRow label={t('crm.leads.fields.owner')} value={lead.owner?.display_name} />
        <DetailRow label={t('crm.fields.created')} value={format.dateTime(lead.created_at)} />
      </AppCard>
      {lead.notes ? (
        <AppCard title={t('crm.customers.fields.notes')}>
          <AppText>{lead.notes}</AppText>
        </AppCard>
      ) : null}
      <ReachList who={lead} title={t('crm.customers.reach')} />
    </>
  );
}
