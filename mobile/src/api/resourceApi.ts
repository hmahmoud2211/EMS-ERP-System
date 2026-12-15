import { apiClient } from './client';
import { listRequest } from './listRequest';
import type { ListResponse } from './types';
import type { PageRequest } from './useInfiniteListQuery';

/** Allowlisted list filters (API_CONVENTIONS §6), such as `{ department_id }`. */
export type ListFilters = Record<string, string | number | boolean | null | undefined>;

export interface ResourceApi<ListItem, Read, Create, Update> {
  list: (
    term: string,
    request: PageRequest,
    filters?: ListFilters,
  ) => Promise<ListResponse<ListItem>>;
  get: (id: string, signal?: AbortSignal) => Promise<Read>;
  create: (body: Create) => Promise<Read>;
  update: (id: string, body: Update) => Promise<Read>;
  remove: (id: string) => Promise<void>;
  /** An action that takes the record's version, such as `activate` (API_CONVENTIONS §3). */
  act: (id: string, action: string, version: number) => Promise<Read>;
}

/**
 * The calls of one REST resource (API_CONVENTIONS §2–§3), such as `/branches`: a list sorted by
 * `sort`, one record, create, update with its version, delete, and the record's actions.
 */
export function resourceApi<ListItem, Read, Create, Update>(
  path: string,
  sort?: string,
): ResourceApi<ListItem, Read, Create, Update> {
  const one = (id: string) => `${path}/${encodeURIComponent(id)}`;
  return {
    async list(term, request, filters = {}) {
      const config = listRequest(term, request, { sort, ...filters });
      const { data } = await apiClient.get<ListResponse<ListItem>>(path, config);
      return data;
    },
    async get(id, signal) {
      const { data } = await apiClient.get<Read>(one(id), { signal });
      return data;
    },
    async create(body) {
      const { data } = await apiClient.post<Read>(path, body);
      return data;
    },
    async update(id, body) {
      const { data } = await apiClient.patch<Read>(one(id), body);
      return data;
    },
    async remove(id) {
      await apiClient.delete(one(id));
    },
    async act(id, action, version) {
      const { data } = await apiClient.post<Read>(`${one(id)}/actions/${action}`, { version });
      return data;
    },
  };
}
