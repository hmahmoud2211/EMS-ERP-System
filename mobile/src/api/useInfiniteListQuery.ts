import { type QueryKey, useInfiniteQuery } from '@tanstack/react-query';
import { useMemo } from 'react';

import type { ListResponse } from './types';

export interface PageRequest {
  /** The previous page's `next_cursor`; absent for the first page (API_CONVENTIONS §5). */
  cursor?: string;
  signal: AbortSignal;
}

export interface InfiniteListOptions<Item> {
  queryKey: QueryKey;
  fetchPage: (request: PageRequest) => Promise<ListResponse<Item>>;
  enabled?: boolean;
}

/** A cursor-paged list (API_CONVENTIONS §5), its pages joined into `items` for `DataList`. */
export function useInfiniteListQuery<Item>({
  queryKey,
  fetchPage,
  enabled,
}: InfiniteListOptions<Item>) {
  const query = useInfiniteQuery({
    queryKey,
    queryFn: ({ pageParam, signal }) => fetchPage({ cursor: pageParam, signal }),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (last) =>
      last.page.has_more ? (last.page.next_cursor ?? undefined) : undefined,
    enabled,
  });
  const items = useMemo(() => query.data?.pages.flatMap((page) => page.items) ?? [], [query.data]);
  /** How many there are in all, where the list was asked to say. */
  const total = query.data?.pages[0]?.page.total ?? null;
  return { ...query, items, total };
}

export type InfiniteListQuery<Item> = ReturnType<typeof useInfiniteListQuery<Item>>;
