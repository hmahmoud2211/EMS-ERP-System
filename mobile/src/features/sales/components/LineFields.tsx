import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormSection, FormSelect, FormTextField } from '@/components';

import type { LineFieldsProps } from '../hooks/useLineFormScreen';

/** What a line offers, then how much of it and at what price, then what it costs. */
export function LineFields({ control, costs, currency, ...props }: LineFieldsProps) {
  const { t } = useTranslation();
  const inCurrency = (label: string) => t('sales.lines.inCurrency', { label, currency });
  return (
    <>
      <FormSection>
        <FormSelect
          control={control}
          name="kind"
          label={t('sales.lines.fields.kind')}
          options={props.kinds}
          required
        />
        {props.product && (
          <FormRecordPicker
            control={control}
            name="product_id"
            label={t('sales.lines.fields.product')}
            helper={t('sales.lines.fields.productHelper')}
            placeholder={t('sales.lines.fields.noProduct')}
            clearable
            {...props.product}
          />
        )}
        <FormTextField
          control={control}
          name="description"
          label={t('sales.lines.fields.description')}
          multiline
          required
        />
        {props.sections && (
          <FormSelect
            control={control}
            name="section_id"
            label={t('sales.lines.fields.section')}
            options={props.sections}
            required
          />
        )}
        {props.positions.length > 1 && (
          <FormSelect
            control={control}
            name="position"
            label={t('sales.fields.position')}
            options={props.positions}
          />
        )}
      </FormSection>
      <FormSection title={t('sales.lines.pricing')}>
        <FormTextField
          control={control}
          name="quantity"
          label={t('sales.lines.fields.quantity')}
          keyboardType="decimal-pad"
          ltr
          required
        />
        <FormTextField
          control={control}
          name="unit"
          label={t('sales.lines.fields.unit')}
          helper={t('sales.lines.fields.unitHelper')}
          required
        />
        <FormTextField
          control={control}
          name="unit_price"
          label={inCurrency(t('sales.lines.fields.unitPrice'))}
          keyboardType="decimal-pad"
          ltr
          required
        />
        {costs && (
          <FormTextField
            control={control}
            name="unit_cost"
            label={inCurrency(t('sales.lines.fields.unitCost'))}
            helper={t('sales.lines.fields.unitCostHelper')}
            keyboardType="decimal-pad"
            ltr
          />
        )}
      </FormSection>
    </>
  );
}
