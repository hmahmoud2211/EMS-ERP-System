import { useTranslation } from 'react-i18next';

import { FormRecordsPicker, FormSection, FormSelect, FormTextField } from '@/components';

import type { SupplierFieldsProps } from '../hooks/useSupplierFormScreen';
import { SupplierReachFields } from './SupplierReachFields';

/** Who a supplier is, how to reach it, how it is paid and delivers, and what goes on its papers. */
export function SupplierFields({ control, categories, currencies }: SupplierFieldsProps) {
  const { t } = useTranslation();
  return (
    <>
      <FormSection>
        <FormTextField control={control} name="name_en" label={t('records.fields.nameEn')} />
        <FormTextField control={control} name="name_ar" label={t('records.fields.nameAr')} />
        <FormRecordsPicker
          control={control}
          name="categories"
          label={t('procurement.suppliers.fields.categories')}
          source={categories}
        />
      </FormSection>
      <SupplierReachFields control={control} />
      <FormSection title={t('procurement.suppliers.terms')}>
        <FormTextField
          control={control}
          name="payment_terms_days"
          label={t('procurement.suppliers.fields.paymentDays')}
          helper={t('procurement.suppliers.fields.paymentDaysHelper')}
          keyboardType="number-pad"
          ltr
        />
        <FormTextField
          control={control}
          name="payment_terms_note"
          label={t('procurement.suppliers.fields.paymentNote')}
          multiline
        />
        <FormTextField
          control={control}
          name="lead_time_days"
          label={t('procurement.suppliers.fields.leadDays')}
          helper={t('procurement.suppliers.fields.leadDaysHelper')}
          keyboardType="number-pad"
          ltr
        />
        <FormSelect
          control={control}
          name="currency_code"
          label={t('procurement.suppliers.fields.currency')}
          options={currencies}
        />
      </FormSection>
      <FormSection title={t('procurement.suppliers.papers')}>
        <FormTextField
          control={control}
          name="tax_registration_no"
          label={t('procurement.suppliers.fields.taxNo')}
          ltr
        />
        <FormTextField
          control={control}
          name="commercial_registration_no"
          label={t('procurement.suppliers.fields.commercialNo')}
          ltr
        />
        <FormTextField
          control={control}
          name="notes"
          label={t('procurement.suppliers.fields.notes')}
          multiline
        />
      </FormSection>
    </>
  );
}
