import type { ListResponse } from './types';
import type { PageRequest } from './useInfiniteListQuery';

/**
 * Every page of a list, for a screen that needs the whole of a short one, such as a tree of
 * departments or the permission catalogue. Long lists page in `DataList` instead.
 */
export async function fetchAllPages<Item>(
  fetchPage: (request: PageRequest) => Promise<ListResponse<Item>>,
  signal: AbortSignal,
): Promise<Item[]> {
  const all: Item[] = [];
  let cursor: string | undefined;
  do {
    const { items, page } = await fetchPage({ cursor, signal });
    all.push(...items);
    cursor = page.has_more ? (page.next_cursor ?? undefined) : undefined;
  } while (cursor);
  return all;
}
