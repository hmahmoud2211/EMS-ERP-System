import { useTranslation } from 'react-i18next';

import { FilterBar, LifecycleBadge, ListItem, ListScreen } from '@/components';

import { WarehouseFilter } from '../components/WarehouseFilter';
import { useAdjustmentsScreen } from '../hooks/useAdjustmentsScreen';

/** What was asked to be put right in the stock, and what was decided. */
export function AdjustmentsScreen() {
  const { t } = useTranslation();
  const screen = useAdjustmentsScreen();
  return (
    <ListScreen
      title={t('inventory.adjustments.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('inventory.operations.search')}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={
        <>
          <FilterBar {...screen.statuses} />
          <WarehouseFilter warehouse={screen.warehouse} />
        </>
      }
      keyExtractor={(adjustment) => adjustment.id}
      renderItem={(adjustment) => {
        const { status, ...row } = screen.row(adjustment);
        return <ListItem {...row} trailing={<LifecycleBadge status={status} />} />;
      }}
      empty={{ title: t('inventory.adjustments.empty'), icon: 'plus-minus-variant' }}
      create={screen.create}
      twoLine
    />
  );
}
