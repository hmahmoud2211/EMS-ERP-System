import { useTranslation } from 'react-i18next';

import {
  FormDateField,
  FormRecordPicker,
  FormSection,
  FormSelect,
  FormTextField,
} from '@/components';

import type { PriceFieldsProps } from '../hooks/useSupplierPriceFormScreen';

/** Whose price it is, of what, how much, and when it is valid. */
export function PriceFields({ control, editing, ...props }: PriceFieldsProps) {
  const { t } = useTranslation();
  return (
    <>
      <FormSection>
        <FormRecordPicker
          control={control}
          name="supplier_id"
          label={t('procurement.suppliers.one')}
          source={props.suppliers}
          valueLabel={props.supplierLabel}
          helper={editing ? t('procurement.prices.locked') : undefined}
          disabled={editing}
          required
        />
        <FormRecordPicker
          control={control}
          name="product_id"
          label={t('procurement.prices.product')}
          source={props.products}
          valueLabel={props.productLabel}
          disabled={editing}
          required
        />
        <FormTextField
          control={control}
          name="supplier_part_number"
          label={t('procurement.prices.partNumber')}
          autoCapitalize="characters"
          ltr
        />
      </FormSection>
      <FormSection>
        <FormSelect
          control={control}
          name="currency_code"
          label={t('procurement.quotations.fields.currency')}
          options={props.currencies}
          disabled={editing}
          required
        />
        <FormTextField
          control={control}
          name="unit_price"
          label={t('procurement.prices.unitPrice')}
          helper={t('procurement.prices.unitPriceHelper')}
          keyboardType="decimal-pad"
          required
          ltr
        />
        <FormTextField
          control={control}
          name="min_quantity"
          label={t('procurement.prices.minQuantity')}
          helper={t('procurement.prices.minQuantityHelper')}
          keyboardType="decimal-pad"
          ltr
        />
        <FormTextField
          control={control}
          name="lead_time_days"
          label={t('procurement.suppliers.fields.leadDays')}
          keyboardType="number-pad"
          ltr
        />
        <FormDateField
          control={control}
          name="valid_from"
          label={t('procurement.prices.validFrom')}
          required
        />
        <FormDateField
          control={control}
          name="valid_until"
          label={t('procurement.prices.validUntil')}
          clearable
        />
      </FormSection>
    </>
  );
}
