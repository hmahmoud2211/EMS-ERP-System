import { useTranslation } from 'react-i18next';

import { FormDateField, FormSelect, FormTextField } from '@/components';

import type { OrderFieldsProps } from '../hooks/useOrderFormScreen';

export interface OrderDeliveryFieldsProps extends Pick<OrderFieldsProps, 'control' | 'contacts'> {
  /** It was sent, so the carrier's number for it may be known. */
  tracked?: boolean;
}

/** How an order comes: what still changes once it is approved. */
export function OrderDeliveryFields({ control, contacts, tracked }: OrderDeliveryFieldsProps) {
  const { t } = useTranslation();
  return (
    <>
      <FormSelect
        control={control}
        name="contact_id"
        label={t('procurement.orders.fields.contact')}
        options={contacts}
      />
      <FormDateField
        control={control}
        name="expected_on"
        label={t('procurement.orders.fields.expectedOn')}
        clearable
      />
      <FormTextField
        control={control}
        name="shipping_method"
        label={t('procurement.orders.fields.shipping')}
      />
      {tracked && (
        <FormTextField
          control={control}
          name="tracking_reference"
          label={t('procurement.orders.fields.tracking')}
          autoCapitalize="characters"
          ltr
        />
      )}
    </>
  );
}
