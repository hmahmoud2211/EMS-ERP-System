import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';

import type { TenderRead } from '../api/tendersApi';
import { useTenderText } from '../hooks/useTenderText';

/** What a tender is, who issued it, when it is due, and what became of it. */
export function TenderCard({ tender }: { tender: TenderRead }) {
  const { t } = useTranslation();
  const text = useTenderText();
  const submitted = text.time(tender.submitted_at);
  const outcome = text.day(tender.outcome_on);
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {tender.title}
      </AppText>
      <LifecycleBadge status={tender.status} />
      <DetailRow label={t('tenders.fields.kind')} value={text.kind(tender.kind)} />
      <DetailRow label={t('tenders.fields.number')} value={tender.number} ltr />
      {tender.reference && (
        <DetailRow label={t('tenders.fields.reference')} value={tender.reference} ltr />
      )}
      <DetailRow label={t('tenders.fields.customer')} value={text.customer(tender)} />
      {tender.opportunity && (
        <DetailRow label={t('tenders.fields.opportunity')} value={tender.opportunity.title} />
      )}
      <DetailRow label={t('tenders.fields.owner')} value={tender.owner?.display_name} />
      <DetailRow
        label={t('tenders.fields.submissionDue')}
        value={text.time(tender.submission_due_at)}
      />
      {tender.estimated_value && (
        <DetailRow
          label={t('tenders.fields.estimatedValue')}
          value={text.money(tender.estimated_value)}
        />
      )}
      {submitted && <DetailRow label={t('tenders.fields.submittedAt')} value={submitted} />}
      {outcome && <DetailRow label={t('tenders.fields.outcomeOn')} value={outcome} />}
      {tender.awarded_value && (
        <DetailRow
          label={t('tenders.fields.awardedValue')}
          value={text.money(tender.awarded_value)}
        />
      )}
      {tender.outcome_note ? (
        <DetailRow label={t('tenders.fields.outcomeNote')} value={tender.outcome_note} />
      ) : null}
      {tender.description ? (
        <DetailRow label={t('tenders.fields.description')} value={tender.description} />
      ) : null}
    </AppCard>
  );
}
