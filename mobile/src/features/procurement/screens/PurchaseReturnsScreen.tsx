import { useTranslation } from 'react-i18next';

import { FilterBar, ListItem, ListScreen } from '@/components';

import { usePurchaseReturnsScreen } from '../hooks/useDeliveryLists';

/** What went back to suppliers. */
export function PurchaseReturnsScreen() {
  const { t } = useTranslation();
  const screen = usePurchaseReturnsScreen();
  return (
    <ListScreen
      title={t('procurement.returns.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('procurement.returns.search')}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={<FilterBar {...screen.filter} />}
      keyExtractor={(back) => back.id}
      renderItem={(back) => <ListItem {...screen.row(back)} />}
      empty={{
        title: t('procurement.returns.none'),
        message: t('procurement.returns.noneMessage'),
        icon: 'undo-variant',
      }}
      twoLine
    />
  );
}
