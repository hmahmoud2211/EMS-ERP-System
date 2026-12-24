import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormRecordPicker, FormScreen, FormTextField } from '@/components';

import { useWarehouseFormScreen } from '../hooks/useWarehouseFormScreen';

/** A new warehouse, or one: the route says which (`/new` or `/edit`). */
export function WarehouseFormScreen() {
  const { t } = useTranslation();
  const { screen, control, editing, branches, branchLabel } = useWarehouseFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <FormRecordPicker
        control={control}
        name="branch_id"
        label={t('inventory.warehouses.branch')}
        helper={t('inventory.warehouses.branchHelper')}
        source={branches}
        valueLabel={branchLabel}
        disabled={editing}
        required
      />
      <FormTextField
        control={control}
        name="address"
        label={t('inventory.warehouses.address')}
        multiline
      />
    </FormScreen>
  );
}
