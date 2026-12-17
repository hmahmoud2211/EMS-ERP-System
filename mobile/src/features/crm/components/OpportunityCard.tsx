import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, MeterBar } from '@/components';
import { useFormatters } from '@/localization';

import type { OpportunityRead } from '../api/crmApi';
import { useCrmText } from '../hooks/useCrmText';
import { useOpportunityRow } from '../hooks/useOpportunityRow';
import { StageBadge } from './StageBadge';

/** What an opportunity is called and worth, how likely it is, and who it is with. */
export function OpportunityCard({ opportunity }: { opportunity: OpportunityRead }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useCrmText();
  const { value, when, late, likely, share, owner } = useOpportunityRow()(opportunity);
  return (
    <>
      <AppCard>
        <AppText variant="title" accessibilityRole="header">
          {opportunity.title}
        </AppText>
        <StageBadge stage={opportunity.stage} />
        {value && <AppText variant="subtitle">{value}</AppText>}
        {when && <AppText tone={late ? 'danger' : 'secondary'}>{when}</AppText>}
        {likely && (
          <>
            <DetailRow label={t('crm.opportunities.likely')} value={likely} />
            <MeterBar share={share} />
          </>
        )}
        {opportunity.lost_reason && (
          <DetailRow
            label={t('crm.opportunities.fields.lostReason')}
            value={text.named(opportunity.lost_reason)}
          />
        )}
        <DetailRow label={t('crm.fields.number')} value={opportunity.number} ltr />
        <DetailRow
          label={t('crm.opportunities.fields.contact')}
          value={opportunity.contact?.name}
        />
        <DetailRow label={t('crm.opportunities.fields.owner')} value={owner} />
        <DetailRow label={t('crm.leads.fields.source')} value={text.named(opportunity.source)} />
        <DetailRow
          label={t('crm.fields.created')}
          value={format.dateTime(opportunity.created_at)}
        />
      </AppCard>
      {opportunity.description ? (
        <AppCard title={t('crm.opportunities.fields.description')}>
          <AppText>{opportunity.description}</AppText>
        </AppCard>
      ) : null}
    </>
  );
}
