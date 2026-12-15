import type { UseQueryResult } from '@tanstack/react-query';
import { useState } from 'react';

import { wholeListQuery } from '@/api';
import { matchingRecords, recordTree, type TreeRecord } from '@/utils/recordTree';

import { useListSearch } from './useListSearch';

/**
 * A whole list of nested records as an outline, such as the departments or the cost centers:
 * searched and collapsed on the device. Shown by a `ListScreen` with `RecordTreeRow`s.
 */
export function useRecordTree<Item extends TreeRecord>(
  query: UseQueryResult<Item[]>,
  parentOf: (item: Item) => string | null | undefined,
) {
  const search = useListSearch();
  const [collapsed, setCollapsed] = useState<ReadonlySet<string>>(new Set());
  const all = query.data ?? [];
  const rows = search.term
    ? matchingRecords(all, search.term)
    : recordTree(all, parentOf, collapsed);
  const toggle = (id: string) =>
    setCollapsed((current) => {
      const next = new Set(current);
      if (!next.delete(id)) next.add(id);
      return next;
    });
  return { search, query: wholeListQuery(query, rows), toggle };
}
