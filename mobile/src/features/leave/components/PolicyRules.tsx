import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow } from '@/components';

import type { LeavePolicy } from '../api/setUpApi';
import { usePolicyText } from '../hooks/usePolicyText';

/** The rules of a policy that began before this leave year: they stay, as past balances were
 * counted by them. */
export function PolicyRules({ policy }: { policy: LeavePolicy }) {
  const { t } = useTranslation();
  const text = usePolicyText();
  return (
    <>
      <AppText tone="secondary">{t('leave.policies.began')}</AppText>
      <AppCard title={t('leave.policies.rules')}>
        {text.rules(policy).map((rule) => (
          <DetailRow key={rule.label} {...rule} />
        ))}
      </AppCard>
    </>
  );
}
