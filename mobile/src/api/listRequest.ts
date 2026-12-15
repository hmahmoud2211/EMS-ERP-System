import type { PageRequest } from './useInfiniteListQuery';

/** Rows in one page of a list (API_CONVENTIONS §5 allows up to 100). */
export const PAGE_SIZE = 30;

/**
 * The request for one page of a list (API_CONVENTIONS §5–§6): the cursor, the search term as
 * `q` (left out when empty), and allowlisted filters.
 */
export function listRequest(
  term: string,
  request: PageRequest,
  filters: Record<string, string | number | boolean | null | undefined> = {},
) {
  return {
    params: { limit: PAGE_SIZE, cursor: request.cursor, q: term || undefined, ...filters },
    signal: request.signal,
  };
}
