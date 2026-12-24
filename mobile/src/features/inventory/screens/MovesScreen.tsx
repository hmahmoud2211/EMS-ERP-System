import { useTranslation } from 'react-i18next';

import { AppText, FilterBar, ListItem, ListScreen } from '@/components';

import { WarehouseFilter } from '../components/WarehouseFilter';
import { useMovesScreen } from '../hooks/useMovesScreen';

/** The stock ledger, newest first: all of it, or one product's. */
export function MovesScreen() {
  const { t } = useTranslation();
  const screen = useMovesScreen();
  return (
    <ListScreen
      title={t('inventory.moves.title')}
      allowed={screen.allowed}
      query={screen.query}
      sort={screen.sort}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={
        <>
          {screen.of && <AppText variant="bodyStrong">{screen.of}</AppText>}
          <FilterBar {...screen.kinds} />
          <WarehouseFilter warehouse={screen.warehouse} />
        </>
      }
      keyExtractor={(move) => move.id}
      renderItem={(move) => <ListItem {...screen.row(move)} />}
      empty={{ title: t('inventory.moves.empty'), icon: 'swap-horizontal' }}
      twoLine
    />
  );
}
