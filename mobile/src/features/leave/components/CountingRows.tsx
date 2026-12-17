import { useTranslation } from 'react-i18next';

import { AppText, DetailRow } from '@/components';

import type { LeaveType } from '../api/setUpApi';

export interface CountingRowsProps {
  type: LeaveType;
  /** The name of the type its leave is taken off as well. */
  alsoDeducts: string | null;
}

/** How a type counts its days. It stays so once the type is there, as the balances go by it. */
export function CountingRows({ type, alsoDeducts }: CountingRowsProps) {
  const { t } = useTranslation();
  return (
    <>
      <AppText tone="secondary">{t('leave.types.countingFixed')}</AppText>
      <DetailRow
        label={t('leave.balances.one')}
        value={t(type.has_balance ? 'leave.types.withBalance' : 'leave.types.withoutBalance')}
      />
      <DetailRow
        label={t('leave.types.dayCount')}
        value={t(`leave.types.counts.${type.day_count}`)}
      />
      {type.also_deducts_from_id && (
        <DetailRow label={t('leave.types.alsoDeducts')} value={alsoDeducts} />
      )}
    </>
  );
}
