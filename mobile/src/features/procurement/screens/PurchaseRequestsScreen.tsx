import { useTranslation } from 'react-i18next';

import { FilterBar, LifecycleBadge, ListItem, ListScreen } from '@/components';

import { usePurchaseRequestsScreen } from '../hooks/usePurchaseRequestsScreen';

/** What was asked to be purchased, and where each request stands. */
export function PurchaseRequestsScreen() {
  const { t } = useTranslation();
  const screen = usePurchaseRequestsScreen();
  return (
    <ListScreen
      title={t('procurement.requests.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('procurement.requests.search')}
      sort={screen.sort}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={<FilterBar {...screen.filter} />}
      keyExtractor={(request) => request.id}
      renderItem={(request) => {
        const { status, ...row } = screen.row(request);
        return <ListItem {...row} trailing={<LifecycleBadge status={status} />} />;
      }}
      empty={{ title: t('procurement.requests.empty'), icon: 'cart-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
