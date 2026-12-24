import { useTranslation } from 'react-i18next';

import { RecordPicker } from '@/components';

import type { useWarehouseFilter } from '../hooks/useWarehouseFilter';

type Filter = ReturnType<typeof useWarehouseFilter>;
export interface WarehouseFilterProps {
  warehouse: Filter['warehouse'];
  /** For a list that knows the bins. */
  bin?: Filter['bin'];
}

/** The pickers above a list that narrow it to a warehouse, and then to one of its bins. */
export function WarehouseFilter({ warehouse, bin }: WarehouseFilterProps) {
  const { t } = useTranslation();
  return (
    <>
      <RecordPicker
        {...warehouse}
        label={t('inventory.warehouses.one')}
        placeholder={t('inventory.warehouses.all')}
        clearable
      />
      {bin && (
        <RecordPicker
          // A picker remembers what was picked, which is another warehouse's now.
          key={warehouse.value}
          {...bin}
          label={t('inventory.bins.one')}
          placeholder={t('inventory.bins.all')}
          clearable
        />
      )}
    </>
  );
}
