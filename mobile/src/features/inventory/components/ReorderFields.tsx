import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormSection, FormTextField } from '@/components';

import type { ReorderFieldsProps } from '../hooks/useReorderPointFormScreen';

/** Of what and where, then how little there may be before it is ordered again. */
export function ReorderFields({ control, editing, unit, ...props }: ReorderFieldsProps) {
  const { t } = useTranslation();
  return (
    <>
      <FormSection>
        <FormRecordPicker
          control={control}
          name="product_id"
          label={t('inventory.reorder.fields.product')}
          source={props.products}
          valueLabel={props.productLabel}
          onChosen={props.onProduct}
          helper={editing ? t('inventory.reorder.locked') : undefined}
          disabled={editing}
          required
        />
        <FormRecordPicker
          control={control}
          name="warehouse_id"
          label={t('inventory.warehouses.one')}
          source={props.warehouses}
          valueLabel={props.warehouseLabel}
          disabled={editing}
          required
        />
      </FormSection>
      <FormSection>
        <FormTextField
          control={control}
          name="minimum_quantity"
          label={t('inventory.reorder.fields.minimum')}
          helper={t('inventory.reorder.fields.minimumHelper')}
          keyboardType="decimal-pad"
          ltr
          required
        />
        <FormTextField
          control={control}
          name="reorder_point"
          label={t('inventory.reorder.fields.point')}
          helper={
            unit
              ? t('inventory.reorder.fields.pointHelper', { unit })
              : t('inventory.reorder.fields.pointHelperPlain')
          }
          keyboardType="decimal-pad"
          ltr
          required
        />
        <FormTextField
          control={control}
          name="reorder_quantity"
          label={t('inventory.reorder.fields.quantity')}
          helper={t('inventory.reorder.fields.quantityHelper')}
          keyboardType="decimal-pad"
          ltr
        />
      </FormSection>
    </>
  );
}
