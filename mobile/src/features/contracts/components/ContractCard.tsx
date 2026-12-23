import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';

import type { ContractRead } from '../api/contractsApi';
import { useContractText } from '../hooks/useContractText';

/** What a contract is, for whom, what it is worth, when it runs, and where it stands. */
export function ContractCard({ contract }: { contract: ContractRead }) {
  const { t } = useTranslation();
  const text = useContractText();
  const { value } = contract;
  const signed = text.day(contract.signed_on);
  const completed = text.day(contract.completed_on);
  const terminated = text.day(contract.terminated_on);
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {contract.title}
      </AppText>
      <LifecycleBadge status={contract.status} />
      <AppText variant="subtitle">{text.money(value.amount, value.currency)}</AppText>
      <DetailRow label={t('contracts.fields.number')} value={contract.number} ltr />
      <DetailRow label={t('contracts.fields.customer')} value={text.customer(contract)} />
      {contract.opportunity && (
        <DetailRow label={t('contracts.fields.opportunity')} value={contract.opportunity.title} />
      )}
      <DetailRow label={t('contracts.fields.owner')} value={contract.owner?.display_name} />
      <DetailRow label={t('contracts.fields.startsOn')} value={text.day(contract.starts_on)} />
      <DetailRow label={t('contracts.fields.endsOn')} value={text.day(contract.ends_on)} />
      {contract.tax_percent && (
        <DetailRow label={t('contracts.fields.tax')} value={text.percent(contract.tax_percent)} />
      )}
      {signed && <DetailRow label={t('contracts.fields.signedOn')} value={signed} />}
      {completed && <DetailRow label={t('contracts.fields.completedOn')} value={completed} />}
      {terminated && <DetailRow label={t('contracts.fields.terminatedOn')} value={terminated} />}
      {contract.termination_reason ? (
        <DetailRow
          label={t('contracts.fields.terminationReason')}
          value={contract.termination_reason}
        />
      ) : null}
    </AppCard>
  );
}
