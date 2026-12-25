import { useTranslation } from 'react-i18next';

import { AppButton, FormRecordPicker, FormSelect, FormTextField } from '@/components';
import { LabelFields } from '@/features/inventory';
import type { FormLine } from '@/hooks/useFormLines';

import { useProcurementText } from '../hooks/useProcurementText';
import type { ReceiptFormState } from '../hooks/useReceiptForm';
import type { ReceiptLineValues } from '../schemas/receiptSchema';

export interface ReceiptLineFieldsProps extends Pick<
  ReceiptFormState,
  'control' | 'setValue' | 'coming' | 'bins' | 'warehouseId'
> {
  row: FormLine<ReceiptLineValues>;
}

/** One thing that came: how much, which lot or which items, and the bin they are put into. */
export function ReceiptLineFields({ row, coming, ...form }: ReceiptLineFieldsProps) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { control, setValue, warehouseId } = form;
  const { line, index } = row;
  const { item } = line;
  const at = `lines.${index}` as const;
  const change = { shouldDirty: true, shouldValidate: true };
  return (
    <>
      <FormSelect
        control={control}
        name={`${at}.order_line_id`}
        label={t('procurement.receipts.what')}
        options={coming.map((each) => ({
          value: each.order_line_id,
          label: each.name,
          description: t('procurement.receipts.left', {
            quantity: text.quantity(each.remaining, each.unit),
          }),
        }))}
        onChosen={(id) =>
          setValue(`${at}.item`, coming.find((each) => each.order_line_id === id) ?? null)
        }
        required
      />
      {item && item.tracking !== 'serial' && (
        <>
          <FormTextField
            control={control}
            name={`${at}.quantity`}
            label={t('procurement.requests.line.quantityIn', { unit: text.unit(item.unit) })}
            helper={t('procurement.receipts.left', {
              quantity: text.quantity(item.remaining, item.unit),
            })}
            keyboardType="decimal-pad"
            ltr
          />
          <AppButton
            label={t('procurement.receipts.all')}
            accessibilityLabel={t('procurement.receipts.allOf', { what: item.name })}
            onPress={() => setValue(`${at}.quantity`, item.remaining, change)}
            variant="tertiary"
          />
        </>
      )}
      {item && (
        <LabelFields
          control={control}
          at={at}
          tracking={item.tracking}
          serials={line.serial_numbers}
          onSerials={(serials) => setValue(`${at}.serial_numbers`, serials, change)}
          many
        />
      )}
      {item?.stocked && warehouseId && (
        <FormRecordPicker
          key={warehouseId}
          control={control}
          name={`${at}.location_id`}
          label={t('inventory.bins.one')}
          helper={t('procurement.receipts.ownBin')}
          source={form.bins}
          valueLabel={line.location_name || undefined}
          onChosen={(bin) => setValue(`${at}.location_name`, bin?.label ?? '')}
          clearable
        />
      )}
    </>
  );
}
