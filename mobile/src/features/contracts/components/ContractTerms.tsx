import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow } from '@/components';

import type { ContractRead } from '../api/contractsApi';
import { useContractText } from '../hooks/useContractText';

/** What was agreed besides the value: the advance, the retention, the warranty, and the payment
 * terms; and for whoever may see them, what it costs and earns. */
export function ContractTerms({ contract }: { contract: ContractRead }) {
  const { t } = useTranslation();
  const text = useContractText();
  const share = (percent: string, amount: { amount: string; currency: string }) =>
    `${text.percent(percent)} · ${text.money(amount.amount, amount.currency)}`;
  const money = (amount: string) => text.money(amount, contract.currency_code);
  const reminder = contract.warranty_remind_days_before;
  return (
    <>
      <AppCard title={t('contracts.terms.title')}>
        <DetailRow
          label={t('contracts.fields.advance')}
          value={share(contract.advance_percent, contract.advance)}
        />
        <DetailRow
          label={t('contracts.fields.retention')}
          value={share(contract.retention_percent, contract.retention)}
        />
        <DetailRow
          label={t('contracts.fields.warranty')}
          value={text.months(contract.warranty_months)}
        />
        {contract.warranty_ends_on && (
          <DetailRow
            label={t('contracts.fields.warrantyEndsOn')}
            value={text.day(contract.warranty_ends_on)}
          />
        )}
        {reminder !== null && (
          <DetailRow label={t('contracts.fields.warrantyRemind')} value={text.days(reminder)} />
        )}
        {contract.payment_terms ? (
          <DetailRow label={t('contracts.fields.paymentTerms')} value={contract.payment_terms} />
        ) : null}
      </AppCard>
      {contract.can_see_financials && (
        <AppCard title={t('contracts.figures.title')}>
          <DetailRow
            label={t('contracts.figures.expectedCost')}
            value={contract.expected_cost && money(contract.expected_cost)}
          />
          <DetailRow
            label={t('contracts.figures.margin')}
            value={contract.margin && money(contract.margin)}
          />
          <DetailRow
            label={t('contracts.figures.marginPercent')}
            value={contract.margin_percent && text.percent(contract.margin_percent)}
          />
        </AppCard>
      )}
    </>
  );
}
