import { useTranslation } from 'react-i18next';

import { FormDateField, FormSection, FormSelect, FormTextField } from '@/components';

import type { QuotationFieldsProps } from '../hooks/useSupplierQuotationFormScreen';

/** What a supplier's quotation says besides its prices. */
export function QuotationFields({
  control,
  today,
  currencies,
}: Pick<QuotationFieldsProps, 'control' | 'today' | 'currencies'>) {
  const { t } = useTranslation();
  return (
    <FormSection>
      <FormTextField
        control={control}
        name="reference"
        label={t('procurement.quotations.fields.reference')}
        autoCapitalize="characters"
        ltr
      />
      <FormDateField
        control={control}
        name="received_on"
        label={t('procurement.quotations.fields.receivedOn')}
        maximumDate={today}
        required
      />
      <FormDateField
        control={control}
        name="valid_until"
        label={t('procurement.quotations.fields.validUntil')}
        clearable
      />
      <FormSelect
        control={control}
        name="currency_code"
        label={t('procurement.quotations.fields.currency')}
        options={currencies}
        required
      />
      <FormTextField
        control={control}
        name="delivery_cost"
        label={t('procurement.quotations.fields.delivery')}
        helper={t('procurement.quotations.fields.deliveryHelper')}
        keyboardType="decimal-pad"
        ltr
      />
      <FormTextField
        control={control}
        name="lead_time_days"
        label={t('procurement.quotations.fields.leadDays')}
        keyboardType="number-pad"
        ltr
      />
      <FormTextField
        control={control}
        name="payment_terms_days"
        label={t('procurement.quotations.fields.paymentDays')}
        keyboardType="number-pad"
        ltr
      />
      <FormTextField
        control={control}
        name="notes"
        label={t('procurement.quotations.fields.notes')}
        multiline
      />
    </FormSection>
  );
}
