import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormScreen, FormTextField } from '@/components';

import type { ReservationRead } from '../api/stockControlApi';
import type { NewOperation } from '../constants/stock';
import { useOperationForm } from '../hooks/useOperationFormScreen';
import { StockLines } from './StockLines';

export interface OperationFormProps {
  kind: NewOperation;
  /** What an issue takes, if it was reserved. */
  reservation?: ReservationRead;
}

/** What comes in, goes out, or moves from one warehouse to another or between two bins. */
export function OperationForm({ kind, reservation }: OperationFormProps) {
  const { t } = useTranslation();
  const { screen, control, places, warehouseLabel, lines } = useOperationForm(kind, reservation);
  const transfer = kind === 'transfer';
  return (
    <FormScreen {...screen}>
      <FormRecordPicker
        control={control}
        name="warehouse_id"
        label={t(transfer ? 'inventory.operations.from' : 'inventory.warehouses.one')}
        source={places.source}
        valueLabel={warehouseLabel}
        onChosen={places.onFrom}
        disabled={reservation !== undefined}
        required
      />
      {transfer && (
        <FormRecordPicker
          control={control}
          name="to_warehouse_id"
          label={t('inventory.operations.to')}
          helper={t('inventory.operations.toHelper')}
          source={places.source}
          onChosen={places.onTo}
          required
        />
      )}
      <FormTextField
        control={control}
        name="note"
        label={t('inventory.operations.note')}
        helper={t(`inventory.operations.noteHelpers.${kind}`)}
        multiline
      />
      {places.from && (!transfer || places.to) && (
        <StockLines key={places.from} {...lines} warehouseId={places.from} />
      )}
    </FormScreen>
  );
}
