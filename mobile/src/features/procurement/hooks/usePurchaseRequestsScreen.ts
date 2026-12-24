import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { type ListView, useViewFilter } from '@/hooks/useViewFilter';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { PurchaseRequestListItem } from '../api/purchasingApi';
import { ASK, purchaseRequests, VIEW } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';

/** What was asked to be purchased, as far as the user's grant reaches (D-167). */
export function usePurchaseRequestsScreen() {
  const { t } = useTranslation();
  const text = useProcurementText();
  const status = useLifecycleLabel();
  const { can, scopeOf } = usePermissions();
  const userId = useSessionSummary()?.userId ?? '';
  const allowed = can(VIEW);
  const search = useListSearch();
  const views: ListView[] = [
    // Whoever sees only their own needs no chip for them.
    ...(scopeOf(VIEW) === 'own'
      ? []
      : [
          {
            value: 'mine',
            label: t('procurement.requests.mine'),
            filters: { requested_by_id: userId },
          },
        ]),
    {
      value: 'preparing',
      label: t('procurement.requests.preparing'),
      filters: { status: ['draft', 'returned'] },
    },
    { value: 'in_review', label: status('in_review'), filters: { status: 'in_review' } },
    {
      value: 'approved',
      label: t('procurement.requests.toBuy'),
      filters: { status: 'approved' },
    },
    {
      value: 'over',
      label: t('procurement.requests.over'),
      filters: { status: ['rejected', 'cancelled'] },
    },
  ];
  const view = useViewFilter(t('procurement.requests.show'), views);
  const { sort, filters } = useListSort([
    { key: 'newest', label: 'sort.newest' },
    { key: 'changed', label: 'sort.latestChange', sort: '-updated_at' },
    { key: 'needed', label: 'procurement.requests.sortNeeded', sort: 'needed_by' },
    { key: 'number', label: 'sort.number', sort: 'number' },
  ]);
  return {
    allowed,
    search,
    filter: view.filter,
    filtered: search.filtered || view.filtered,
    clear: () => {
      search.clear();
      view.clear();
    },
    sort,
    query: purchaseRequests.useList(search.term, allowed, { ...view.filters, ...filters }),
    row: (request: PurchaseRequestListItem) => {
      const needed = text.day(request.needed_by);
      return {
        title: request.title,
        subtitle: joinDetails([request.number, text.origin(request)]),
        meta: joinDetails([
          request.estimated_total && text.money(request.estimated_total),
          needed && t('procurement.requests.neededBy', { date: needed }),
          request.requested_by?.display_name,
        ]),
        status: request.status,
        onPress: () =>
          router.push({
            pathname: ROUTES.purchaseRequest,
            params: { purchaseRequestId: request.id },
          }),
      };
    },
    create: can(ASK)
      ? {
          label: t('procurement.requests.new'),
          onPress: () => router.push(ROUTES.newPurchaseRequest),
        }
      : null,
  };
}
