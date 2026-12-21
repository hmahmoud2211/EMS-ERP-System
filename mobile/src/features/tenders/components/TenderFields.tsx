import { useTranslation } from 'react-i18next';

import {
  DetailRow,
  FormDateField,
  FormRecordPicker,
  FormSection,
  FormSelect,
  FormSwitch,
  FormTextField,
} from '@/components';
import { OwnerField } from '@/features/crm';

import type { TenderFieldsProps } from '../hooks/useTenderFormScreen';

/** What a tender is and who issued it, when it is due, which offers it asks for, and the rest. */
export function TenderFields({ control, editing, ...props }: TenderFieldsProps) {
  const { t } = useTranslation();
  const customer = t('tenders.fields.customer');
  return (
    <>
      <FormSection>
        <FormSelect
          control={control}
          name="kind"
          label={t('tenders.fields.kind')}
          options={props.kinds}
          required
        />
        <FormTextField control={control} name="title" label={t('tenders.fields.title')} required />
        {editing ? (
          <DetailRow label={customer} value={props.customerLabel} />
        ) : (
          <FormRecordPicker
            control={control}
            name="customer_id"
            label={customer}
            source={props.customers}
            onChosen={props.onCustomer}
            required
          />
        )}
        <FormTextField
          control={control}
          name="reference"
          label={t('tenders.fields.reference')}
          helper={t('tenders.fields.referenceHelper')}
          ltr
        />
        {props.opportunities && (
          <FormRecordPicker
            control={control}
            name="opportunity_id"
            label={t('tenders.fields.opportunity')}
            source={props.opportunities}
            valueLabel={props.opportunityLabel}
            clearable
          />
        )}
        <OwnerField
          control={control}
          name="owner_user_id"
          label={t('tenders.fields.owner')}
          helper={t('tenders.fields.ownerHelper')}
          choice={props.owner}
        />
      </FormSection>
      <FormSection title={t('tenders.form.submission')}>
        <FormDateField control={control} name="date" label={t('tenders.fields.dueDate')} required />
        <FormDateField
          control={control}
          name="time"
          mode="time"
          label={t('tenders.fields.dueTime')}
          required
        />
        {!editing && (
          <FormSelect
            control={control}
            name="reminder"
            label={t('tenders.fields.reminder')}
            options={props.reminders}
          />
        )}
        <FormSwitch
          control={control}
          name="needs_technical_offer"
          label={t('tenders.fields.needsTechnical')}
        />
        <FormSwitch
          control={control}
          name="needs_commercial_offer"
          label={t('tenders.fields.needsCommercial')}
        />
      </FormSection>
      <FormSection title={t('tenders.form.value')}>
        <FormSelect
          control={control}
          name="currency_code"
          label={t('tenders.fields.currency')}
          options={props.currencies}
          required
        />
        <FormTextField
          control={control}
          name="estimated_value"
          label={t('tenders.fields.estimatedValue')}
          keyboardType="decimal-pad"
          ltr
        />
        <FormTextField
          control={control}
          name="description"
          label={t('tenders.fields.description')}
          multiline
        />
      </FormSection>
    </>
  );
}
