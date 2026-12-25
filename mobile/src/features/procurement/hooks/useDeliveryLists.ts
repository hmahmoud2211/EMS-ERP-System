import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { useViewFilter } from '@/hooks/useViewFilter';
import { usePermissions } from '@/permissions';

import { RETURN_REASONS } from '../constants/procurement';
import { goodsReceipts, purchaseReturns, RECEIVE, VIEW } from './useProcurementQueries';
import { useReceiptRow, useReturnRow } from './useReceiptRow';

/** What came, for the orders and into the warehouses that the user sees (D-170). */
export function useGoodsReceiptsScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const search = useListSearch();
  const { sort, filters } = useListSort([
    { key: 'newest', label: 'sort.newest' },
    { key: 'received', label: 'procurement.receipts.sortReceived', sort: '-received_on' },
    { key: 'number', label: 'sort.number', sort: 'number' },
  ]);
  return {
    allowed,
    search,
    sort,
    query: goodsReceipts.useList(search.term, allowed, filters),
    row: useReceiptRow(),
    create: can(RECEIVE)
      ? {
          label: t('procurement.receipts.new'),
          onPress: () => router.push(ROUTES.newGoodsReceipt),
        }
      : null,
  };
}

/** What went back to suppliers, and why. One is made from what came. */
export function usePurchaseReturnsScreen() {
  const { t } = useTranslation();
  const allowed = usePermissions().can(VIEW);
  const search = useListSearch();
  const view = useViewFilter(
    t('procurement.returns.fields.reason'),
    (['rejected', ...RETURN_REASONS] as const).map((reason) => ({
      value: reason,
      label: t(`procurement.returns.reasons.${reason}`),
      filters: { reason },
    })),
  );
  return {
    allowed,
    search,
    filter: view.filter,
    filtered: search.filtered || view.filtered,
    clear: () => {
      search.clear();
      view.clear();
    },
    query: purchaseReturns.useList(search.term, allowed, view.filters),
    row: useReturnRow(),
  };
}
