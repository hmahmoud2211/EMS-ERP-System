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
  /** With the action's `Idempotency-Key` (`useActionKey`), so a repeat creates nothing more. */
  create: (body: Create, headers?: Record<string, string>) => Promise<Read>;
  update: (id: string, body: Update) => Promise<Read>;
  remove: (id: string) => Promise<void>;
  /** An action on the record, such as `activate`, with its version and what else it takes. */
  act: (
    id: string,
    action: string,
    body: { version?: number; [field: string]: unknown },
    headers?: Record<string, string>,
  ) => Promise<Read>;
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
    async create(body, headers) {
      const { data } = await apiClient.post<Read>(path, body, { headers });
      return data;
    },
    async update(id, body) {
      const { data } = await apiClient.patch<Read>(one(id), body);
      return data;
    },
    async remove(id) {
      await apiClient.delete(one(id));
    },
    async act(id, action, body, headers) {
      const url = `${one(id)}/actions/${action}`;
      const { data } = await apiClient.post<Read>(url, body, { headers });
      return data;
    },
  };
}
