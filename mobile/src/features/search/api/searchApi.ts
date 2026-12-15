import { apiClient, type Schema } from '@/api';

export type SearchResult = Schema<'SearchResult'>;
export type SearchResults = Schema<'SearchResults'>;

/** The shortest search the API takes (D-094). */
export const SHORTEST_SEARCH = 2;

/** The best matches for some words, in every module the user may open or in one kind of record. */
export async function search(
  term: string,
  entityType: string | null,
  signal?: AbortSignal,
): Promise<SearchResults> {
  const params = { q: term, entity_type: entityType ?? undefined };
  const { data } = await apiClient.get<SearchResults>('/search', { params, signal });
  return data;
}
