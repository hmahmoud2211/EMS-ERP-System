import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { useStatusFilter } from '@/hooks/useStatusFilter';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { RfqListItem } from '../api/purchasingApi';
import { MANAGE_RFQS, rfqs, VIEW } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';

/** What suppliers are asked to quote for, and how many did (D-168). */
export function useRfqsScreen() {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const search = useListSearch();
  const status = useStatusFilter(['draft', 'sent', 'closed', 'cancelled'] as const);
  const { sort, filters } = useListSort([
    { key: 'newest', label: 'sort.newest' },
    { key: 'due', label: 'procurement.rfqs.sortDue', sort: 'respond_by' },
    { key: 'changed', label: 'sort.latestChange', sort: '-updated_at' },
    { key: 'number', label: 'sort.number', sort: 'number' },
  ]);
  return {
    allowed,
    search,
    filter: status.filter,
    filtered: search.filtered || status.filtered,
    clear: () => {
      search.clear();
      status.clear();
    },
    sort,
    query: rfqs.useList(search.term, allowed, { ...status.filters, ...filters }),
    row: (rfq: RfqListItem) => {
      const due = text.day(rfq.respond_by);
      return {
        title: rfq.title,
        subtitle: joinDetails([rfq.number, rfq.purchase_request.number]),
        meta: joinDetails([
          t('procurement.rfqs.answers', {
            quoted: text.number(rfq.quotation_count),
            asked: text.number(rfq.supplier_count),
          }),
          due && t('procurement.rfqs.respondBy', { date: due }),
        ]),
        status: rfq.status,
        onPress: () => router.push({ pathname: ROUTES.rfq, params: { rfqId: rfq.id } }),
      };
    },
    create: can(MANAGE_RFQS)
      ? { label: t('procurement.rfqs.new'), onPress: () => router.push(ROUTES.newRfq) }
      : null,
  };
}
