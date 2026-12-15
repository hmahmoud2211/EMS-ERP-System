import { useTranslation } from 'react-i18next';

import { FormDateRangeField, FormRecordPicker, FormScreen, FormSelect } from '@/components';

import { useDelegationFormScreen } from '../hooks/useDelegationFormScreen';

/** Lets a colleague decide the user's approvals for some days (D-089). */
export function DelegationFormScreen() {
  const { t } = useTranslation();
  const { screen, control, people, manages, types } = useDelegationFormScreen();
  return (
    <FormScreen {...screen}>
      {manages && (
        <FormRecordPicker
          control={control}
          name="delegator_user_id"
          label={t('approvals.fields.delegator')}
          helper={t('approvals.delegations.delegatorHelper')}
          source={people}
          placeholder={t('approvals.delegations.myself')}
          clearable
        />
      )}
      <FormRecordPicker
        control={control}
        name="delegate_user_id"
        label={t('approvals.fields.delegate')}
        source={people}
        required
      />
      <FormDateRangeField
        control={control}
        name="days"
        label={t('approvals.fields.days')}
        helper={t('approvals.delegations.daysHelper')}
        required
      />
      {types.length > 1 && (
        <FormSelect
          control={control}
          name="request_type_id"
          label={t('approvals.fields.requestType')}
          options={types}
          searchable
        />
      )}
    </FormScreen>
  );
}
