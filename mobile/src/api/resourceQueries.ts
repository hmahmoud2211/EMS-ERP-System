import { useQuery } from '@tanstack/react-query';

import { createQueryKeys } from './queryKeys';
import type { RecordOption, RecordSource } from './recordSource';
import type { ListFilters, ResourceApi } from './resourceApi';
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
