import { useTranslation } from 'react-i18next';

import {
  FormDateField,
  FormRadioGroup,
  FormScreen,
  FormSelect,
  FormTextField,
  SectionHeader,
} from '@/components';

import { useAdjustmentFormScreen } from '../hooks/useAdjustmentFormScreen';

const DIRECTIONS = ['give', 'take'] as const;

/** Giving an employee days of leave, or taking some away, with a reason they see. */
export function AdjustmentFormScreen() {
  const { t } = useTranslation();
  const { screen, control, employee, types, earliest, latest } = useAdjustmentFormScreen();
  return (
    <FormScreen {...screen}>
      <SectionHeader title={employee} />
      <FormSelect
        control={control}
        name="leave_type_id"
        label={t('leave.fields.type')}
        options={types}
        required
      />
      <FormRadioGroup
        control={control}
        name="direction"
        label={t('leave.adjustments.what')}
        options={DIRECTIONS.map((value) => ({ value, label: t(`leave.adjustments.${value}`) }))}
        required
      />
      <FormTextField
        control={control}
        name="days"
        label={t('leave.fields.days')}
        keyboardType="decimal-pad"
        maxLength={6}
        required
      />
      <FormDateField
        control={control}
        name="effective_on"
        label={t('leave.adjustments.on')}
        minimumDate={earliest}
        maximumDate={latest}
        required
      />
      <FormTextField
        control={control}
        name="reason"
        label={t('leave.fields.reason')}
        helper={t('leave.adjustments.reasonHelper')}
        multiline
        required
      />
    </FormScreen>
  );
}
