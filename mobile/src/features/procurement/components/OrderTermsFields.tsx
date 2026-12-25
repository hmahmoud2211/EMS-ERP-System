import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormSection, FormTextField } from '@/components';

import type { OrderFieldsProps } from '../hooks/useOrderFormScreen';
import { OrderDeliveryFields } from './OrderDeliveryFields';

/** Where an order goes, how it comes, and how it is paid. */
export function OrderTermsFields(props: OrderFieldsProps) {
  const { t } = useTranslation();
  const { control } = props;
  return (
    <>
      <FormSection title={t('procurement.orders.delivery')}>
        <FormRecordPicker
          control={control}
          name="warehouse_id"
          label={t('procurement.orders.fields.warehouse')}
          helper={t('procurement.orders.fields.warehouseHelper')}
          source={props.warehouses}
          valueLabel={props.warehouseLabel}
          clearable
        />
        <FormTextField
          control={control}
          name="delivery_address"
          label={t('procurement.orders.fields.address')}
          multiline
        />
        <FormTextField
          control={control}
          name="delivery_terms"
          label={t('procurement.orders.fields.deliveryTerms')}
          helper={t('procurement.orders.fields.deliveryTermsHelper')}
        />
        <OrderDeliveryFields {...props} />
      </FormSection>
      <FormSection title={t('procurement.orders.payment')}>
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
          name="payment_terms_days"
          label={t('procurement.quotations.fields.paymentDays')}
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
          name="notes"
          label={t('procurement.orders.fields.notes')}
          multiline
        />
      </FormSection>
    </>
  );
}
