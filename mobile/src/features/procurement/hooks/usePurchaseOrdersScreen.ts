import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { useViewFilter } from '@/hooks/useViewFilter';
import { usePermissions } from '@/permissions';

import { ORDER_OPEN } from '../constants/procurement';
import { useOrderRow } from './useOrderRow';
import { ORDER, purchaseOrders, SEE_PRICES, VIEW } from './useProcurementQueries';
import { useSupplierFilter } from './useSupplierFilter';

/** What suppliers are asked to deliver, as far as the user's grant reaches (D-169); a link may open
 * it on one of the chips. */
export function usePurchaseOrdersScreen() {
  const { t } = useTranslation();
  const status = useLifecycleLabel();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const { show } = useLocalSearchParams<{ show?: string }>();
  const search = useListSearch();
  const supplier = useSupplierFilter(allowed);
  const view = useViewFilter(
    t('procurement.orders.show'),
    [
      {
        value: 'preparing',
        label: t('procurement.requests.preparing'),
        filters: { status: ['draft', 'returned'] },
      },
      { value: 'in_review', label: status('in_review'), filters: { status: 'in_review' } },
      {
        value: 'approved',
        label: t('procurement.orders.toSend'),
        filters: { status: 'approved' },
      },
      {
        value: 'coming',
        label: t('procurement.orders.coming'),
        filters: { status: [...ORDER_OPEN] },
      },
      {
        value: 'came',
        label: t('procurement.orders.over'),
        filters: { status: ['received', 'billed', 'closed'] },
      },
      {
        value: 'dead',
        label: t('procurement.requests.over'),
        filters: { status: ['rejected', 'cancelled'] },
      },
    ],
    show,
  );
  const { sort, filters } = useListSort([
    { key: 'newest', label: 'sort.newest' },
    { key: 'expected', label: 'procurement.orders.sortExpected', sort: 'expected_on' },
    { key: 'changed', label: 'sort.latestChange', sort: '-updated_at' },
    { key: 'number', label: 'sort.number', sort: 'number' },
  ]);
  return {
    allowed,
    search,
    filter: view.filter,
    supplier: supplier.picker,
    filtered: search.filtered || view.filtered || supplier.filtered,
    clear: () => {
      search.clear();
      view.clear();
      supplier.clear();
    },
    sort,
    query: purchaseOrders.useList(search.term, allowed, {
      ...view.filters,
      ...supplier.filters,
      ...filters,
    }),
    row: useOrderRow(),
    create:
      can(ORDER) && can(SEE_PRICES)
        ? {
            label: t('procurement.orders.new'),
            onPress: () => router.push(ROUTES.newPurchaseOrder),
          }
        : null,
  };
}
