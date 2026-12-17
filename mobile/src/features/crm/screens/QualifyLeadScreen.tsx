import { useTranslation } from 'react-i18next';

import {
  FormDateField,
  FormRecordPicker,
  FormScreen,
  FormSelect,
  FormTextField,
} from '@/components';

import { useQualifyLeadScreen } from '../hooks/useQualifyLeadScreen';

/** What a lead becomes: an opportunity, of which customer, and where in the pipeline. */
export function QualifyLeadScreen() {
  const { t } = useTranslation();
  const { screen, control, customers, customerLabel, newName, stages } = useQualifyLeadScreen();
  return (
    <FormScreen {...screen}>
      <FormRecordPicker
        control={control}
        name="customer_id"
        label={t('crm.leads.fields.customer')}
        helper={t('crm.leads.qualify.customerHelper', { name: newName })}
        source={customers}
        valueLabel={customerLabel}
        clearable
      />
      <FormTextField
        control={control}
        name="title"
        label={t('crm.opportunities.fields.title')}
        required
      />
      <FormSelect
        control={control}
        name="stage_id"
        label={t('crm.opportunities.fields.stage')}
        placeholder={t('crm.opportunities.firstStage')}
        options={stages}
      />
      <FormDateField
        control={control}
        name="expected_close_on"
        label={t('crm.opportunities.fields.closes')}
        clearable
      />
    </FormScreen>
  );
}
