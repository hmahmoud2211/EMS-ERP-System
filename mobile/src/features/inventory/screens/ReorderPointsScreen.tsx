import { useTranslation } from 'react-i18next';

import { FilterBar, ListItem, ListScreen } from '@/components';

import { ReorderBadge } from '../components/ReorderBadge';
import { WarehouseFilter } from '../components/WarehouseFilter';
import { useReorderPointsScreen } from '../hooks/useReorderPointsScreen';

/** When each product is ordered again in each warehouse, and what has run low. */
export function ReorderPointsScreen() {
  const { t } = useTranslation();
  const screen = useReorderPointsScreen();
  return (
    <ListScreen
      title={t('inventory.reorder.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('inventory.stock.search')}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={
        <>
          <FilterBar {...screen.view} />
          <WarehouseFilter warehouse={screen.warehouse} />
        </>
      }
      keyExtractor={(rule) => rule.id}
      renderItem={(rule) => {
        const { due, belowMinimum, ...row } = screen.row(rule);
        return (
          <ListItem {...row} trailing={<ReorderBadge due={due} belowMinimum={belowMinimum} />} />
        );
      }}
      empty={{ title: t('inventory.reorder.empty'), icon: 'cart-arrow-down' }}
      create={screen.create}
      twoLine
    />
  );
}
