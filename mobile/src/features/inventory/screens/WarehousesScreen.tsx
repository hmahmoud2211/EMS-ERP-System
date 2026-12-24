import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useWarehousesScreen } from '../hooks/useWarehousesScreen';

/** Where stock is kept. */
export function WarehousesScreen() {
  const { t } = useTranslation();
  const { row, ...list } = useWarehousesScreen();
  return (
    <ListScreen
      {...list}
      title={t('inventory.warehouses.title')}
      searchLabel={t('inventory.searchSetUp')}
      keyExtractor={(warehouse) => warehouse.id}
      renderItem={(warehouse) => <RecordRow {...row(warehouse)} />}
      empty={{ title: t('inventory.warehouses.empty'), icon: 'warehouse' }}
      twoLine
    />
  );
}
