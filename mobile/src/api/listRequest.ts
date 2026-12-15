import type { PageRequest } from './useInfiniteListQuery';

type FilterValue = string | number | boolean | null | undefined;
/** Allowlisted list filters (API_CONVENTIONS §6), such as `{ department_id }`; a list of values
 * finds any of them. */
export type ListFilters = Record<string, FilterValue | readonly string[]>;

/** Rows in one page of a list (API_CONVENTIONS §5 allows up to 100). */
export const PAGE_SIZE = 30;

/**
 * The request for one page of a list (API_CONVENTIONS §5–§6): the cursor, the search term as
 * `q` (left out when empty), and allowlisted filters.
 */
export function listRequest(term: string, request: PageRequest, filters: ListFilters = {}) {
  return {
    params: { limit: PAGE_SIZE, cursor: request.cursor, q: term || undefined, ...filters },
    signal: request.signal,
  };
}
