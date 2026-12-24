import { useTranslation } from 'react-i18next';

import {
  FormRecordPicker,
  FormRecordsPicker,
  FormScreen,
  FormTextField,
  NoticeCard,
} from '@/components';

import { useCountFormScreen } from '../hooks/useCountFormScreen';

/** Begins a count: of which warehouse, and of all of it or some bins. */
export function CountFormScreen() {
  const { t } = useTranslation();
  const { screen, control, warehouses, warehouseId, onWarehouse, bins } = useCountFormScreen();
  return (
    <FormScreen {...screen}>
      <FormRecordPicker
        control={control}
        name="warehouse_id"
        label={t('inventory.warehouses.one')}
        source={warehouses}
        onChosen={onWarehouse}
        required
      />
      {warehouseId && (
        <FormRecordsPicker
          key={warehouseId}
          control={control}
          name="bins"
          label={t('inventory.bins.title')}
          helper={t('inventory.counts.binsHelper')}
          source={bins}
        />
      )}
      <FormTextField
        control={control}
        name="note"
        label={t('inventory.operations.note')}
        multiline
      />
      <NoticeCard
        title={t('inventory.counts.offlineTitle')}
        message={t('inventory.counts.offlineMessage')}
      />
    </FormScreen>
  );
}
