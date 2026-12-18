import { useTranslation } from 'react-i18next';

import {
  DetailRow,
  FormDateField,
  FormRadioGroup,
  FormRecordPicker,
  FormSection,
  FormSelect,
  FormTextField,
} from '@/components';
import { OwnerField } from '@/features/crm';

import type { QuotationFieldsProps } from '../hooks/useQuotationFormScreen';

/** Whom a quotation is for and in what currency, then its discount and tax, then its terms. */
export function QuotationFields({ control, editing, discount, ...props }: QuotationFieldsProps) {
  const { t } = useTranslation();
  const customer = t('sales.fields.customer');
  return (
    <>
      <FormSection>
        <FormTextField control={control} name="title" label={t('sales.fields.title')} required />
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
        <FormSelect
          control={control}
          name="contact_id"
          label={t('sales.fields.contact')}
          options={props.contacts}
        />
        {props.opportunities && (
          <FormRecordPicker
            control={control}
            name="opportunity_id"
            label={t('sales.fields.opportunity')}
            source={props.opportunities}
            valueLabel={props.opportunityLabel}
            clearable
          />
        )}
        <FormSelect
          control={control}
          name="currency_code"
          label={t('sales.fields.currency')}
          options={props.currencies}
          required
        />
        <FormDateField
          control={control}
          name="valid_until"
          label={t('sales.fields.validUntil')}
          helper={t('sales.fields.validUntilHelper')}
          clearable
        />
        <OwnerField
          control={control}
          name="owner_user_id"
          label={t('sales.fields.owner')}
          helper={t('sales.fields.ownerHelper')}
          choice={props.owner}
        />
      </FormSection>
      <FormSection title={t('sales.form.pricing')}>
        <FormRadioGroup
          control={control}
          name="discount"
          label={t('sales.fields.discount')}
          options={props.discounts}
        />
        {discount === 'percent' && (
          <FormTextField
            control={control}
            name="discount_percent"
            label={t('sales.fields.discountPercent')}
            keyboardType="decimal-pad"
            ltr
            required
          />
        )}
        {discount === 'amount' && (
          <FormTextField
            control={control}
            name="discount_amount"
            label={t('sales.fields.discountAmount')}
            keyboardType="decimal-pad"
            ltr
            required
          />
        )}
        <FormTextField
          control={control}
          name="tax_percent"
          label={t('sales.fields.taxPercent')}
          helper={t('sales.fields.taxHelper')}
          keyboardType="decimal-pad"
          ltr
        />
      </FormSection>
      <FormSection title={t('sales.terms.title')}>
        {(['payment_terms', 'delivery_terms', 'notes'] as const).map((name) => (
          <FormTextField
            key={name}
            control={control}
            name={name}
            label={t(TERM_LABELS[name])}
            multiline
          />
        ))}
      </FormSection>
    </>
  );
}

const TERM_LABELS = {
  payment_terms: 'sales.fields.paymentTerms',
  delivery_terms: 'sales.fields.deliveryTerms',
  notes: 'sales.fields.notes',
} as const;
