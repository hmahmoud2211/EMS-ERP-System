import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';

import type { QuotationRead } from '../api/salesApi';
import { useSalesText } from '../hooks/useSalesText';

/** What a quotation is for and whom, what it comes to, and where its current revision stands. */
export function QuotationCard({ quotation }: { quotation: QuotationRead }) {
  const { t } = useTranslation();
  const text = useSalesText();
  const { revision } = quotation;
  const sent = text.day(revision.sent_on);
  const answered = text.day(revision.answered_on);
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {quotation.title}
      </AppText>
      <LifecycleBadge status={quotation.status} />
      <AppText variant="subtitle">{text.money(revision.total, revision.currency_code)}</AppText>
      <DetailRow label={t('sales.fields.number')} value={quotation.number} ltr />
      <DetailRow label={t('sales.fields.revision')} value={text.count(revision.revision_no)} />
      <DetailRow label={t('sales.fields.customer')} value={text.customer(quotation.customer)} />
      <DetailRow label={t('sales.fields.contact')} value={revision.contact?.name} />
      {quotation.opportunity && (
        <DetailRow label={t('sales.fields.opportunity')} value={quotation.opportunity.title} />
      )}
      <DetailRow label={t('sales.fields.owner')} value={quotation.owner?.display_name} />
      <DetailRow label={t('sales.fields.validUntil')} value={text.day(revision.valid_until)} />
      {sent && <DetailRow label={t('sales.fields.sentOn')} value={sent} />}
      {answered && <DetailRow label={t('sales.fields.answeredOn')} value={answered} />}
      {revision.answer_note ? (
        <DetailRow label={t('sales.fields.answerNote')} value={revision.answer_note} />
      ) : null}
    </AppCard>
  );
}
