import { useTranslation } from 'react-i18next';

import { ChoiceSheet, FilterBar, ListItem, ListScreen } from '@/components';

import { WarehouseFilter } from '../components/WarehouseFilter';
import { useOperationsScreen } from '../hooks/useOperationsScreen';

/** Receipts, issues, transfers, returns, and adjustments, by their number or their note. */
export function OperationsScreen() {
  const { t } = useTranslation();
  const screen = useOperationsScreen();
  return (
    <>
      <ListScreen
        title={t('inventory.operations.title')}
        allowed={screen.allowed}
        query={screen.query}
        search={screen.search}
        searchLabel={t('inventory.operations.search')}
        filtered={screen.filtered}
        onClearFilters={screen.clear}
        header={
          <>
            <FilterBar {...screen.kinds} />
            <WarehouseFilter warehouse={screen.warehouse} />
          </>
        }
        keyExtractor={(operation) => operation.id}
        renderItem={(operation) => <ListItem {...screen.row(operation)} />}
        empty={{ title: t('inventory.operations.empty'), icon: 'swap-horizontal' }}
        create={screen.create}
        twoLine
      />
      <ChoiceSheet {...screen.choice} />
    </>
  );
}
