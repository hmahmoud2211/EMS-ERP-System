import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { useStatusFilter } from '@/hooks/useStatusFilter';
import { joinDetails, useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import type { EntryListItem, EntryStatus } from '../api/entriesApi';
import { entries } from './useFinanceQueries';

const STATUSES: readonly EntryStatus[] = ['draft', 'posted', 'reversed'];

/** The ledger's entries, the latest first, found by number or description. */
export function useJournalEntriesScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const label = useLifecycleLabel();
  const { can } = usePermissions();
  const allowed = can('finance.journal_entries.view');
  const search = useListSearch();
  const status = useStatusFilter(STATUSES);
  const { sort, filters } = useListSort([
    { key: 'newest', label: 'sort.newest' },
    { key: 'oldest', label: 'sort.oldest', sort: 'entry_date,created_at' },
    { key: 'number', label: 'sort.number', sort: 'number' },
  ]);
  return {
    allowed,
    search,
    sort,
    query: entries.useList(search.term, allowed, { ...status.filters, ...filters }),
    filter: status.filter,
    filtered: search.filtered || status.filtered,
    onClearFilters: () => {
      search.clear();
      status.clear();
    },
    row: (entry: EntryListItem) => {
      const texts = {
        title: entry.description,
        subtitle: joinDetails([
          entry.number ?? entry.journal.code,
          format.calendarDate(entry.entry_date),
        ]),
      };
      // A draft's total is known once it is posted, at that day's rates.
      const total = entry.total ? format.money(entry.total, entry.base_currency_code) : undefined;
      return {
        ...texts,
        total,
        status: entry.status,
        accessibilityLabel: [texts.title, texts.subtitle, total, label(entry.status)]
          .filter(Boolean)
          .join(', '),
        onPress: () =>
          router.push({ pathname: ROUTES.journalEntry, params: { entryId: entry.id } }),
      };
    },
    create: can('finance.journal_entries.create')
      ? { label: t('finance.entries.new'), onPress: () => router.push(ROUTES.newJournalEntry) }
      : null,
  };
}
