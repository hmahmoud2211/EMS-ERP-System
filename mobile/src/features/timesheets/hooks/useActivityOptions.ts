import { useMemo } from 'react';

import type { SelectOption } from '@/components';

import type { ActivitySummary } from '../api/setUpApi';
import { useActivityChoicesQuery } from './useTimesheetQueries';
import { useTimesheetText } from './useTimesheetText';

/** The activities to choose from, and the entry's own, which stays although it was closed since. */
export function useActivityOptions(own: ActivitySummary | null, enabled: boolean) {
  const text = useTimesheetText();
  const query = useActivityChoicesQuery(enabled);
  const { data } = query;
  return useMemo(() => {
    const active: ActivitySummary[] = data ?? [];
    const isClosed = own !== null && !active.some((each) => each.id === own.id);
    const all = isClosed ? [own, ...active] : active;
    return {
      query,
      find: (id: string | null) => all.find((each) => each.id === id),
      options: all.map((each): SelectOption => ({
        value: each.id,
        label: text.named(each),
        description: each.code,
      })),
    };
  }, [data, own, query, text]);
}
