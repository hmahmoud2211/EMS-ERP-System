import type { QueryKey } from '@tanstack/react-query';

import type { ListResponse } from './types';
import type { PageRequest } from './useInfiniteListQuery';

/** A record as a picker lists it. */
export interface RecordOption {
  id: string;
  /** Translated or the record's own name, as the user reads it. */
  label: string;
  description?: string;
}

/** Where a picker finds its records: a searchable, cursor-paged list of the API (Rule §20). */
export interface RecordSource<Item> {
  queryKey: (term: string) => QueryKey;
  fetchPage: (term: string, request: PageRequest) => Promise<ListResponse<Item>>;
  toOption: (item: Item) => RecordOption;
}
