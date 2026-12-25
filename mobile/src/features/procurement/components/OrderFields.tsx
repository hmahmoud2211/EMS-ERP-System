import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormSection, FormSelect, FormTextField } from '@/components';

import type { OrderFieldsProps } from '../hooks/useOrderFormScreen';

/** What an order is for, and from whom. All but its title is chosen once. */
export function OrderFields({ control, editing, ...props }: OrderFieldsProps) {
  const { t } = useTranslation();
  return (
    <FormSection>
      <FormRecordPicker
        control={control}
        name="purchase_request_id"
        label={t('procurement.orders.fields.request')}
        helper={editing ? undefined : t('procurement.orders.direct')}
        source={props.requests}
        valueLabel={props.requestLabel}
        disabled={editing}
        required
      />
      <FormTextField
        control={control}
        name="title"
        label={t('procurement.orders.fields.title')}
        required
      />
      <FormRecordPicker
        control={control}
        name="supplier_id"
        label={t('procurement.orders.fields.supplier')}
        source={props.suppliers}
        valueLabel={props.supplierLabel}
        onChosen={props.onSupplier}
        disabled={editing}
        required
      />
      {!editing && (
        <FormSelect
          control={control}
          name="currency_code"
          label={t('procurement.orders.fields.currency')}
          options={props.currencies}
          required
        />
      )}
    </FormSection>
  );
}
