import { useTranslation } from 'react-i18next';

import {
  FormDateField,
  FormLines,
  FormRecordPicker,
  FormScreen,
  FormSection,
  FormTextField,
} from '@/components';
import { ScanButton, serialsIn } from '@/features/inventory';
import { joinDetails } from '@/localization';

import type { PurchaseOrderRead } from '../api/orderingApi';
import { useProcurementText } from '../hooks/useProcurementText';
import { useReceiptForm } from '../hooks/useReceiptForm';
import { hasCome, isSerial, type ReceiptLineValues } from '../schemas/receiptSchema';
import { ReceiptLineFields } from './ReceiptLineFields';

/** What of an order came, line by line, and where it is put. */
export function ReceiptForm({ order }: { order: PurchaseOrderRead }) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const form = useReceiptForm(order);
  const { control, coming, scan } = form;
  const describe = (line: ReceiptLineValues) => {
    const { item, quantity } = line;
    if (!item) return { title: t('procurement.receipts.what') };
    const counted = isSerial(item) ? String(serialsIn(line.serial_numbers).length) : quantity;
    const left = t('procurement.receipts.left', {
      quantity: text.quantity(item.remaining, item.unit),
    });
    return {
      title: item.name,
      quantity: hasCome(line) ? text.quantity(counted, item.unit) : undefined,
      details: hasCome(line)
        ? joinDetails([line.lot_number, line.location_name])
        : joinDetails([t('procurement.receipts.notCounted'), left]),
    };
  };
  return (
    <FormScreen
      {...form.screen}
      title={t('procurement.receipts.new')}
      saveLabel={t('procurement.receipts.save')}
      allowed
    >
      <FormSection title={joinDetails([order.number, text.named(order.supplier)])}>
        <FormDateField
          control={control}
          name="received_on"
          label={t('procurement.receipts.fields.receivedOn')}
          maximumDate={form.today}
          required
        />
        <FormTextField
          control={control}
          name="delivery_note"
          label={t('procurement.receipts.fields.deliveryNote')}
          helper={t('procurement.receipts.fields.deliveryNoteHelper')}
          ltr
        />
        {coming.some(({ stocked }) => stocked) && (
          <>
            <FormRecordPicker
              control={control}
              name="warehouse_id"
              label={t('inventory.warehouses.one')}
              source={form.warehouses}
              valueLabel={form.warehouseLabel}
              onChosen={form.onWarehouse}
              required
            />
            {form.warehouseId && (
              <FormRecordPicker
                key={form.warehouseId}
                control={control}
                name="location_id"
                label={t('procurement.receipts.bin')}
                helper={t('procurement.receipts.binHelper')}
                source={form.bins}
                clearable
              />
            )}
          </>
        )}
      </FormSection>
      <ScanButton label={t('procurement.receipts.scan')} onScanned={scan.find} />
      <FormLines
        title={t('procurement.receipts.lines')}
        lines={form.lines}
        describe={describe}
        renderFields={(row) => <ReceiptLineFields {...form} row={row} />}
      />
      <FormSection>
        <FormTextField
          control={control}
          name="note"
          label={t('procurement.receipts.fields.note')}
          multiline
        />
      </FormSection>
    </FormScreen>
  );
}
