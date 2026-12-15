import { useQuery } from '@tanstack/react-query';

import { fetchAllPages } from './fetchAllPages';
import { createQueryKeys } from './queryKeys';
import type { RecordOption, RecordSource } from './recordSource';
import type { ListFilters } from './listRequest';
import type { ResourceApi } from './resourceApi';
import { useInfiniteListQuery } from './useInfiniteListQuery';

/**
 * The query hooks of one resource (ARCHITECTURE §5): its paged list, one record, and a source
 * for pickers, all under the resource's query keys.
 */
export function resourceQueries<ListItem, Read>(
  name: string,
  api: Pick<ResourceApi<ListItem, Read, unknown, unknown>, 'list' | 'get'>,
) {
  const keys = createQueryKeys(name);
  return {
    keys,
    /** The records matching `term` and `filters`; `enabled` waits for the user's grant. */
    useList(term: string, enabled = true, filters: ListFilters = {}) {
      return useInfiniteListQuery({
        queryKey: keys.list({ term, ...filters }),
        fetchPage: (request) => api.list(term, request, filters),
        enabled,
      });
    },
    /** Every record matching `filters`, for a short list shown or searched whole, such as a tree
     * of departments. */
    useAll(enabled = true, filters: ListFilters = {}) {
      return useQuery({
        queryKey: [...keys.lists(), 'all', filters],
        queryFn: ({ signal }) =>
          fetchAllPages((request) => api.list('', request, { limit: 100, ...filters }), signal),
        enabled,
      });
    },
    useOne(id: string | null | undefined, enabled = true) {
      return useQuery({
        queryKey: keys.detail(id ?? ''),
        queryFn: ({ signal }) => api.get(id ?? '', signal),
        enabled: enabled && Boolean(id),
      });
    },
    source(
      toOption: (item: ListItem) => RecordOption,
      filters: ListFilters = {},
    ): RecordSource<ListItem> {
      return {
        queryKey: (term) => keys.list({ term, picker: true, ...filters }),
        fetchPage: (term, request) => api.list(term, request, filters),
        toOption,
      };
    },
  };
}
