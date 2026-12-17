import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import type { RecordSource } from '@/api';
import { AppText, FormRadioGroup, FormRecordPicker, FormSwitch } from '@/components';

import type { LeaveType } from '../api/setUpApi';
import type { TypeValues } from '../schemas/setUpSchemas';

const DAY_COUNTS = ['working_days', 'calendar_days'] as const;

export interface CountingFieldsProps {
  control: Control<TypeValues>;
  hasBalance: boolean;
  /** The types with a balance, which this one's leave may be taken off as well. */
  deductible: RecordSource<LeaveType>;
}

/** How a new type counts its days, which is said once. */
export function CountingFields({ control, hasBalance, deductible }: CountingFieldsProps) {
  const { t } = useTranslation();
  return (
    <>
      <AppText tone="secondary">{t('leave.types.countingOnce')}</AppText>
      <FormSwitch
        control={control}
        name="has_balance"
        label={t('leave.types.withBalance')}
        description={t(
          hasBalance ? 'leave.types.withBalanceHelper' : 'leave.types.withoutBalanceHelper',
        )}
      />
      <FormRadioGroup
        control={control}
        name="day_count"
        label={t('leave.types.dayCount')}
        options={DAY_COUNTS.map((value) => ({
          value,
          label: t(`leave.types.counts.${value}`),
          description: t(`leave.types.countsHelper.${value}`),
        }))}
        required
      />
      <FormRecordPicker
        control={control}
        name="also_deducts_from_id"
        label={t('leave.types.alsoDeducts')}
        helper={t('leave.types.alsoDeductsHelper')}
        source={deductible}
      />
    </>
  );
}
