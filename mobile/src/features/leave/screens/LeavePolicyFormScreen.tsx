import { useTranslation } from 'react-i18next';

import { DetailRow, FormDateField, FormRecordPicker, FormScreen, FormSelect } from '@/components';

import { AccrualFields, LimitFields } from '../components/PolicyFields';
import { PolicyRules } from '../components/PolicyRules';
import { useLeavePolicyFormScreen } from '../hooks/useLeavePolicyFormScreen';

/** The rules of a type of leave: for whom, from when, what it gives, and its limits. */
export function LeavePolicyFormScreen() {
  const { t } = useTranslation();
  const form = useLeavePolicyFormScreen();
  const { control, record, began, earliest } = form;
  return (
    <FormScreen {...form.screen}>
      {record ? (
        <>
          <DetailRow label={t('leave.fields.type')} value={record.type} />
          <DetailRow label={t('leave.policies.for')} value={record.place} />
        </>
      ) : (
        <>
          <FormSelect
            control={control}
            name="leave_type_id"
            label={t('leave.fields.type')}
            options={form.types}
            onChosen={form.onType}
            required
          />
          <FormRecordPicker
            control={control}
            name="branch_id"
            label={t('leave.policies.branch')}
            helper={t('leave.policies.branchHelper')}
            source={form.branches}
          />
        </>
      )}
      <FormDateField
        control={control}
        name="starts_on"
        label={t('leave.policies.startsOn')}
        minimumDate={earliest.start}
        disabled={began !== null}
        required
      />
      <FormDateField
        control={control}
        name="ends_on"
        label={t('leave.policies.endsOn')}
        helper={t('leave.policies.endsOnHelper')}
        minimumDate={earliest.end}
        clearable
      />
      {began ? (
        <PolicyRules policy={began} />
      ) : (
        <>
          {form.hasBalance && <AccrualFields control={control} />}
          <LimitFields control={control} />
        </>
      )}
    </FormScreen>
  );
}
