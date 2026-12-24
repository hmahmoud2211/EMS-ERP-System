import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormScreen, FormSelect, FormTextField } from '@/components';

import { StockLines } from '../components/StockLines';
import { useAdjustmentFormScreen } from '../hooks/useAdjustmentFormScreen';

/** What is damaged, lost, found, or wrong in the ledger, for somebody else to approve. */
export function AdjustmentFormScreen() {
  const { t } = useTranslation();
  const { screen, control, places, reason, reasons, onReason, lines } = useAdjustmentFormScreen();
  return (
    <FormScreen {...screen}>
      <FormSelect
        control={control}
        name="reason"
        label={t('inventory.adjustments.reason')}
        options={reasons}
        onChosen={onReason}
        required
      />
      <FormRecordPicker
        control={control}
        name="warehouse_id"
        label={t('inventory.warehouses.one')}
        source={places.source}
        onChosen={places.onFrom}
        required
      />
      <FormTextField
        control={control}
        name="note"
        label={t('inventory.operations.note')}
        helper={t('inventory.adjustments.noteHelper')}
        multiline
      />
      {places.from && reason && (
        <StockLines key={`${places.from}-${lines.way}`} {...lines} warehouseId={places.from} />
      )}
    </FormScreen>
  );
}
