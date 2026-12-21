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

import type { TenderListItem } from '../api/tendersApi';
import { CREATE, tenders, VIEW } from './useTenderQueries';
import { useTenderText } from './useTenderText';

/** The tenders that the user sees (D-129): everybody's, or those of the people they cover. The
 * soonest submission deadline first. */
export function useTendersScreen() {
  const { t } = useTranslation();
  const text = useTenderText();
  const { can, scopeOf } = usePermissions();
  const userId = useSessionSummary()?.userId ?? '';
  const allowed = can(VIEW);
  const search = useListSearch();
  const views: { value: string; label: string; filters: ListFilters }[] = [
    ...(scopeOf(VIEW) === 'own'
      ? []
      : [{ value: 'mine', label: t('tenders.list.mine'), filters: { owner_user_id: userId } }]),
    { value: 'open', label: t('lifecycle.open'), filters: { status: 'open' } },
    { value: 'submitted', label: t('lifecycle.submitted'), filters: { status: 'submitted' } },
    { value: 'awarded', label: t('lifecycle.awarded'), filters: { status: 'awarded' } },
    {
      value: 'closed',
      label: t('tenders.list.closed'),
      filters: { status: ['lost', 'declined', 'cancelled'] },
    },
  ];
  const [chosen, setChosen] = useState<string | null>(null);
  const view = views.find(({ value }) => value === chosen);
  const { sort, filters } = useListSort([
    { key: 'due', label: 'tenders.list.soonest' },
    { key: 'newest', label: 'sort.newest', sort: '-created_at' },
    { key: 'number', label: 'sort.number', sort: '-number' },
    { key: 'title', label: 'sort.recordTitle', sort: 'title' },
  ]);
  return {
    allowed,
    search,
    filter: { label: t('tenders.list.show'), options: views, value: chosen, onChange: setChosen },
    filtered: search.filtered || view !== undefined,
    clear: () => {
      search.clear();
      setChosen(null);
    },
    sort,
    query: tenders.useList(search.term, allowed, { ...view?.filters, ...filters }),
    deadlines: () => router.push(ROUTES.tenderDeadlines),
    row: (tender: TenderListItem) => ({
      title: tender.title,
      subtitle: joinDetails([tender.number, text.customer(tender)]),
      meta: joinDetails([
        t('tenders.list.due', { time: text.time(tender.submission_due_at) }),
        text.money(tender.estimated_value),
      ]),
      status: tender.status,
      onPress: () => router.push({ pathname: ROUTES.tender, params: { tenderId: tender.id } }),
    }),
    create: can(CREATE)
      ? { label: t('tenders.new'), onPress: () => router.push(ROUTES.newTender) }
      : null,
  };
}
