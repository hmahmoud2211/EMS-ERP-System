import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ListFilters } from '@/api';
import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { QuotationListItem } from '../api/salesApi';
import { CREATE, quotations, VIEW } from './useSalesQueries';
import { useSalesText } from './useSalesText';

/** What the customer answered, or would have if it had in time. */
const ANSWERED = ['accepted', 'declined', 'expired'];

/** The quotations that the user sees (D-126): everybody's, or those of the people they cover. */
export function useQuotationsScreen() {
  const { t } = useTranslation();
  const text = useSalesText();
  const { can, scopeOf } = usePermissions();
  const userId = useSessionSummary()?.userId ?? '';
  const allowed = can(VIEW);
  const search = useListSearch();
  const views: { value: string; label: string; filters: ListFilters }[] = [
    ...(scopeOf(VIEW) === 'own'
      ? []
      : [{ value: 'mine', label: t('sales.list.mine'), filters: { owner_user_id: userId } }]),
    {
      value: 'working',
      label: t('sales.list.working'),
      filters: { status: ['draft', 'returned'] },
    },
    { value: 'review', label: t('lifecycle.in_review'), filters: { status: 'in_review' } },
    { value: 'approved', label: t('lifecycle.approved'), filters: { status: 'approved' } },
    { value: 'sent', label: t('lifecycle.sent'), filters: { status: 'sent' } },
    { value: 'answered', label: t('sales.list.answered'), filters: { status: ANSWERED } },
  ];
  const [chosen, setChosen] = useState<string | null>(null);
  const view = views.find(({ value }) => value === chosen);
  const { sort, filters } = useListSort([
    { key: 'newest', label: 'sort.newest' },
    { key: 'changed', label: 'sort.latestChange', sort: '-updated_at' },
    { key: 'number', label: 'sort.number', sort: '-number' },
    { key: 'title', label: 'sort.recordTitle', sort: 'title' },
  ]);
  return {
    allowed,
    search,
    filter: { label: t('sales.list.show'), options: views, value: chosen, onChange: setChosen },
    filtered: search.filtered || view !== undefined,
    clear: () => {
      search.clear();
      setChosen(null);
    },
    sort,
    query: quotations.useList(search.term, allowed, { ...view?.filters, ...filters }),
    row: (quotation: QuotationListItem) => ({
      title: quotation.title,
      subtitle: joinDetails([quotation.number, text.customer(quotation.customer)]),
      meta: joinDetails([
        text.money(quotation.total.amount, quotation.total.currency),
        quotation.revision_no > 1 && text.revision(quotation.revision_no),
      ]),
      status: quotation.status,
      onPress: () =>
        router.push({ pathname: ROUTES.quotation, params: { quotationId: quotation.id } }),
    }),
    create: can(CREATE)
      ? { label: t('sales.new'), onPress: () => router.push(ROUTES.newQuotation) }
      : null,
  };
}
export type QuotationRowText = ReturnType<ReturnType<typeof useQuotationsScreen>['row']>;
