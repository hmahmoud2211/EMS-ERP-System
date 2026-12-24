import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormScreen, FormTextField } from '@/components';

import { LineQuantityFields } from '../components/LineQuantityFields';
import { LineStockFields } from '../components/LineStockFields';
import { useReservationFormScreen } from '../hooks/useReservationFormScreen';

/** Keeps something in stock for a job, so that nobody else takes it. */
export function ReservationFormScreen() {
  const { t } = useTranslation();
  const { screen, control, places, line } = useReservationFormScreen();
  return (
    <FormScreen {...screen}>
      <FormTextField
        control={control}
        name="note"
        label={t('inventory.reservations.fields.for')}
        helper={t('inventory.reservations.forHelper')}
        multiline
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
      {places.from && (
        <>
          <LineStockFields key={places.from} {...line} warehouseId={places.from} />
          <LineQuantityFields {...line} warehouseId={places.from} />
        </>
      )}
    </FormScreen>
  );
}
