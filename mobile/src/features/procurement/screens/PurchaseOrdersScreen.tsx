import { useTranslation } from 'react-i18next';

import { FilterBar, LifecycleBadge, ListItem, ListScreen } from '@/components';

import { SupplierFilter } from '../components/SupplierFilter';
import { usePurchaseOrdersScreen } from '../hooks/usePurchaseOrdersScreen';

/** What suppliers are asked to deliver, and where each order stands. */
export function PurchaseOrdersScreen() {
  const { t } = useTranslation();
  const screen = usePurchaseOrdersScreen();
  return (
    <ListScreen
      title={t('procurement.orders.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('procurement.requests.search')}
      sort={screen.sort}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={
        <>
          <FilterBar {...screen.filter} />
          <SupplierFilter picker={screen.supplier} />
        </>
      }
      keyExtractor={(order) => order.id}
      renderItem={(order) => {
        const { status, ...row } = screen.row(order);
        return <ListItem {...row} trailing={<LifecycleBadge status={status} />} />;
      }}
      empty={{ title: t('procurement.orders.empty'), icon: 'clipboard-list-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
