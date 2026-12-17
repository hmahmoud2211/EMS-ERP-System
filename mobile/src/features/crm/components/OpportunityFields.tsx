import { useTranslation } from 'react-i18next';

import {
  DetailRow,
  FormCurrencyField,
  FormDateField,
  FormRecordPicker,
  FormSection,
  FormSelect,
  FormTextField,
} from '@/components';

import type { OpportunityFieldsProps } from '../hooks/useOpportunityFormScreen';
import { OwnerField } from './OwnerField';

/** What may be sold and to whom, then what it is worth, how likely it is, and when it closes. */
export function OpportunityFields({ control, editing, ...props }: OpportunityFieldsProps) {
  const { t } = useTranslation();
  const customer = t('crm.leads.fields.customer');
  return (
    <>
      <FormSection>
        <FormTextField
          control={control}
          name="title"
          label={t('crm.opportunities.fields.title')}
          required
        />
        {editing ? (
          <DetailRow label={customer} value={props.customerLabel} />
        ) : (
          <FormRecordPicker
            control={control}
            name="customer_id"
            label={customer}
            source={props.customers}
            valueLabel={props.customerLabel}
            onChosen={props.onCustomer}
            required
          />
        )}
        <FormSelect
          control={control}
          name="contact_id"
          label={t('crm.opportunities.fields.contact')}
          options={props.contacts}
        />
      </FormSection>
      <FormSection title={t('crm.opportunities.forecast')}>
        {!editing && (
          <FormSelect
            control={control}
            name="stage_id"
            label={t('crm.opportunities.fields.stage')}
            placeholder={t('crm.opportunities.firstStage')}
            options={props.stages}
          />
        )}
        <FormCurrencyField
          control={control}
          name="value"
          label={t('crm.fields.value')}
          currencies={props.currencies}
        />
        <FormTextField
          control={control}
          name="probability"
          label={t('crm.opportunities.fields.probability')}
          helper={editing ? undefined : t('crm.opportunities.probabilityHelper')}
          keyboardType="decimal-pad"
          ltr
        />
        <FormDateField
          control={control}
          name="expected_close_on"
          label={t('crm.opportunities.fields.closes')}
          clearable
        />
      </FormSection>
      <FormSection title={t('crm.leads.more')}>
        <FormRecordPicker
          control={control}
          name="source_id"
          label={t('crm.leads.fields.source')}
          source={props.sources}
          valueLabel={props.sourceLabel}
          clearable
        />
        <OwnerField
          control={control}
          name="owner_user_id"
          label={t('crm.opportunities.fields.owner')}
          helper={t('crm.ownerHelper')}
          choice={props.owner}
        />
        <FormTextField
          control={control}
          name="description"
          label={t('crm.opportunities.fields.description')}
          multiline
        />
      </FormSection>
    </>
  );
}
