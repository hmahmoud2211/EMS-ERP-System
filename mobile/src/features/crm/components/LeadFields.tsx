import { useTranslation } from 'react-i18next';

import { FormCurrencyField, FormRecordPicker, FormSection, FormTextField } from '@/components';

import type { LeadFieldsProps } from '../hooks/useLeadFormScreen';
import { OwnerField } from './OwnerField';

/** What somebody needs, who they are, and where they heard of the company. */
export function LeadFields({ control, ...props }: LeadFieldsProps) {
  const { t } = useTranslation();
  return (
    <>
      <FormSection>
        <FormTextField
          control={control}
          name="subject"
          label={t('crm.leads.fields.subject')}
          helper={t('crm.leads.subjectHelper')}
          required
        />
      </FormSection>
      <FormSection title={t('crm.leads.who')}>
        <FormRecordPicker
          control={control}
          name="customer_id"
          label={t('crm.leads.fields.customer')}
          helper={t('crm.leads.customerHelper')}
          source={props.customers}
          valueLabel={props.customerLabel}
          clearable
        />
        {!props.known && (
          <FormTextField
            control={control}
            name="company_name"
            label={t('crm.leads.fields.company')}
          />
        )}
        <FormTextField control={control} name="contact_name" label={t('crm.leads.fields.person')} />
        <FormTextField control={control} name="job_title" label={t('crm.contacts.jobTitle')} />
        <FormTextField
          control={control}
          name="phone"
          label={t('crm.contacts.phone')}
          keyboardType="phone-pad"
          ltr
        />
        <FormTextField
          control={control}
          name="email"
          label={t('crm.contacts.email')}
          keyboardType="email-address"
          autoCapitalize="none"
          ltr
        />
        <FormTextField control={control} name="city" label={t('crm.customers.fields.city')} />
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
        <FormCurrencyField
          control={control}
          name="value"
          label={t('crm.fields.value')}
          currencies={props.currencies}
        />
        <OwnerField
          control={control}
          name="owner_user_id"
          label={t('crm.leads.fields.owner')}
          helper={t('crm.ownerHelper')}
          choice={props.owner}
        />
        <FormTextField
          control={control}
          name="notes"
          label={t('crm.customers.fields.notes')}
          multiline
        />
      </FormSection>
    </>
  );
}
