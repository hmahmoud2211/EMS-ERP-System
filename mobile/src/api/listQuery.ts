import type { UseQueryResult } from '@tanstack/react-query';

import type { InfiniteListQuery } from './useInfiniteListQuery';

/**
 * What a `DataList` shows: a cursor-paged query from `useInfiniteListQuery`, or a whole list the
 * API returns at once (`wholeListQuery`).
 */
export type DataListQuery<Item> = Pick<
  InfiniteListQuery<Item>,
  'items' | 'isPending' | 'fetchStatus' | 'isError' | 'error' | 'isRefetching'
> & {
  total?: number | null;
  refetch: () => unknown;
  hasNextPage: boolean;
  isFetchingNextPage: boolean;
  isFetchNextPageError: boolean;
  fetchNextPage: () => unknown;
};

/** A short list the API returns in one answer, such as `{items}`, as one page with no next. */
export function wholeListQuery<Item>(
  query: UseQueryResult<unknown>,
  items: readonly Item[],
): DataListQuery<Item> {
  return {
    items: [...items],
    isPending: query.isPending,
    fetchStatus: query.fetchStatus,
    isError: query.isError,
    error: query.error,
    isRefetching: query.isRefetching,
    refetch: query.refetch,
    hasNextPage: false,
    isFetchingNextPage: false,
    isFetchNextPageError: false,
    fetchNextPage: () => undefined,
  };
}
