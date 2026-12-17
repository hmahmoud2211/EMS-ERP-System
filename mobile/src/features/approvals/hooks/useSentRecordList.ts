import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { DataListQuery, ListFilters } from '@/api';
import type { AppTab } from '@/components';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { useListSearch } from '@/hooks/useListSearch';
import { useStatusFilter } from '@/hooks/useStatusFilter';

import { APPROVAL_FILTERS } from '../utils/approvalStatuses';

type View = 'mine' | 'all';

export interface SentRecordItem {
  id: string;
  status: string;
}

export interface SentRecordTexts {
  title: string;
  subtitle: string;
  meta?: string;
}

export interface SentRecordListOptions<Item extends SentRecordItem> {
  /** Whether the module is on. */
  enabled: boolean;
  /** Which of the two lists the user has: their own as an employee, and those they may see. */
  views: Readonly<Record<View, boolean>>;
  lists: Readonly<
    Record<
      View,
      { useList: (term: string, enabled: boolean, filters: ListFilters) => DataListQuery<Item> }
    >
  >;
  /** A row's words: the employee's name isn't needed among one's own. */
  describe: (item: Item, own: boolean) => SentRecordTexts;
  open: (item: Item) => void;
  /** The statuses to choose from, where they aren't the engine's own. */
  statuses?: readonly string[];
  /** Asking for one, under one's own; null when there is nobody to ask. */
  create: { label: string; onPress: () => void } | null;
}

/** The records of one kind that the user sent for approval, and those of the employees they may
 * see. Shown by `SentRecordList`. */
export function useSentRecordList<Item extends SentRecordItem>(
  options: SentRecordListOptions<Item>,
) {
  const { t } = useTranslation();
  const label = useLifecycleLabel();
  const { enabled, views, lists, describe, open, create, statuses = APPROVAL_FILTERS } = options;
  const tabs: AppTab<View>[] = [];
  if (views.mine) tabs.push({ value: 'mine', label: t('approvals.records.mine') });
  if (views.all) tabs.push({ value: 'all', label: t('approvals.records.all') });
  const [chosen, setView] = useState<View | null>(null);
  const view = tabs.find((tab) => tab.value === chosen)?.value ?? tabs[0]?.value ?? null;
  const own = view === 'mine';
  const allowed = enabled && view !== null;
  const search = useListSearch();
  const status = useStatusFilter<string>(statuses);
  const list = lists[view ?? 'mine'];
  return {
    allowed,
    tabs: { tabs, value: view ?? 'mine', onChange: setView },
    search,
    // One's own all carry the same name.
    searchLabel: t(own ? 'approvals.searchMine' : 'approvals.records.search'),
    query: list.useList(search.term, allowed, status.filters),
    filter: status.filter,
    filtered: search.filtered || status.filtered,
    onClearFilters: () => {
      search.clear();
      status.clear();
    },
    row: (item: Item) => {
      const texts = describe(item, own);
      return {
        ...texts,
        status: item.status,
        accessibilityLabel: [texts.title, texts.subtitle, texts.meta, label(item.status)]
          .filter(Boolean)
          .join(t('app.listSeparator')),
        onPress: () => open(item),
      };
    },
    create: own ? create : null,
  };
}
