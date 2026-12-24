import { useQuery } from '@tanstack/react-query';

import { fetchAllPages } from '@/api';
import { KEPT_OFFLINE } from '@/offline';

import { countsApi } from '../api/stockControlApi';
import { counts } from './useStockQueries';

/** What was counted, sent one after the other. */
export const COUNT_LANE = 'inventory-counts';

// Beside the count's own key: each counted line asks for the count again, but not for all of them.
export const countLinesKey = (countId: string) => ['inventory-count-lines', countId] as const;
export const openCountsKey = [...counts.keys.lists(), 'open'] as const;

/** The counts that are going on, all of them: kept on the device, to go on counting without a
 * network. What the ledger expects isn't in them. */
export function useOpenCountsQuery(enabled: boolean) {
  return useQuery({
    queryKey: openCountsKey,
    queryFn: ({ signal }) =>
      fetchAllPages(
        (request) => countsApi.list('', request, { limit: 100, status: 'open' }),
        signal,
      ),
    enabled,
    ...KEPT_OFFLINE,
  });
}

/** One count, kept on the device too. */
export function useCountQuery(countId: string, enabled: boolean) {
  return useQuery({
    queryKey: counts.keys.detail(countId),
    queryFn: ({ signal }) => countsApi.get(countId, signal),
    enabled: enabled && countId !== '',
    ...KEPT_OFFLINE,
  });
}

/** Every line of a count, to search and scan on the device. */
export function useCountLinesQuery(countId: string, enabled: boolean) {
  return useQuery({
    queryKey: countLinesKey(countId),
    queryFn: ({ signal }) =>
      fetchAllPages((request) => countsApi.lines(countId, request, { limit: 100 }), signal),
    enabled: enabled && countId !== '',
    ...KEPT_OFFLINE,
  });
}
