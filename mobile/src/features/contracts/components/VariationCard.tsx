import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';

import type { VariationDetail } from '../api/contractsApi';
import { useContractText } from '../hooks/useContractText';

/** What a variation order changes in its contract, what it costs, and what the customer said. */
export function VariationCard({ variation }: { variation: VariationDetail }) {
  const { t } = useTranslation();
  const text = useContractText();
  const currency = variation.currency_code;
  const answered = text.day(variation.answered_on);
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {variation.title}
      </AppText>
      <LifecycleBadge status={variation.status} />
      <AppText variant="subtitle">{text.amount(variation.amount, currency, true)}</AppText>
      <DetailRow label={t('contracts.variations.fields.number')} value={variation.number} ltr />
      <DetailRow
        label={t('contracts.variations.fields.contract')}
        value={variation.contract_title}
      />
      <DetailRow
        label={t('contracts.variations.fields.extension')}
        value={text.days(variation.extension_days)}
      />
      {variation.cost_estimate !== undefined && (
        <DetailRow
          label={t('contracts.variations.fields.costEstimate')}
          value={variation.cost_estimate && text.money(variation.cost_estimate, currency)}
        />
      )}
      <DetailRow
        label={t('contracts.variations.fields.billOn')}
        value={text.day(variation.bill_on) ?? t('contracts.milestones.onEvent')}
      />
      {answered && (
        <DetailRow label={t('contracts.variations.fields.answeredOn')} value={answered} />
      )}
      {variation.answer_note ? (
        <DetailRow
          label={t('contracts.variations.fields.answerNote')}
          value={variation.answer_note}
        />
      ) : null}
      {variation.description ? (
        <DetailRow
          label={t('contracts.variations.fields.description')}
          value={variation.description}
        />
      ) : null}
    </AppCard>
  );
}
