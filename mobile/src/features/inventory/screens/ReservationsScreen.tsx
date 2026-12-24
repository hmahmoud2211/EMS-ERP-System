import { useTranslation } from 'react-i18next';

import { FilterBar, LifecycleBadge, ListItem, ListScreen } from '@/components';

import { WarehouseFilter } from '../components/WarehouseFilter';
import { useReservationsScreen } from '../hooks/useReservationsScreen';

/** Stock that is kept for something, such as a job next week. */
export function ReservationsScreen() {
  const { t } = useTranslation();
  const screen = useReservationsScreen();
  return (
    <ListScreen
      title={t('inventory.reservations.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('inventory.reservations.search')}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={
        <>
          <FilterBar {...screen.statuses} />
          <WarehouseFilter warehouse={screen.warehouse} />
        </>
      }
      keyExtractor={(reservation) => reservation.id}
      renderItem={(reservation) => {
        const { status, ...row } = screen.row(reservation);
        return <ListItem {...row} trailing={<LifecycleBadge status={status} />} />;
      }}
      empty={{ title: t('inventory.reservations.empty'), icon: 'lock-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
