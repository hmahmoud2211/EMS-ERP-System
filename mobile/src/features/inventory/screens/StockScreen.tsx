import { useTranslation } from 'react-i18next';

import { ListItem, ListScreen } from '@/components';

import { WarehouseFilter } from '../components/WarehouseFilter';
import { useStockScreen } from '../hooks/useStockScreen';

/** What is on hand, by warehouse and bin. */
export function StockScreen() {
  const { t } = useTranslation();
  const screen = useStockScreen();
  return (
    <ListScreen
      title={t('inventory.stock.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('inventory.stock.search')}
      sort={screen.sort}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={<WarehouseFilter warehouse={screen.place.warehouse} bin={screen.place.bin} />}
      keyExtractor={(held) => held.id}
      renderItem={(held) => <ListItem {...screen.row(held)} />}
      empty={{ title: t('inventory.stock.empty'), icon: 'cube-outline' }}
      twoLine
    />
  );
}
