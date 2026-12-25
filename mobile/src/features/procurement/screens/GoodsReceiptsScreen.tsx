import { useTranslation } from 'react-i18next';

import { ListItem, ListScreen } from '@/components';

import { useGoodsReceiptsScreen } from '../hooks/useDeliveryLists';

/** What suppliers delivered. */
export function GoodsReceiptsScreen() {
  const { t } = useTranslation();
  const screen = useGoodsReceiptsScreen();
  return (
    <ListScreen
      title={t('procurement.receipts.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('procurement.receipts.search')}
      sort={screen.sort}
      keyExtractor={(receipt) => receipt.id}
      renderItem={(receipt) => <ListItem {...screen.row(receipt)} />}
      empty={{ title: t('procurement.receipts.none'), icon: 'package-variant-closed' }}
      create={screen.create}
      twoLine
    />
  );
}
