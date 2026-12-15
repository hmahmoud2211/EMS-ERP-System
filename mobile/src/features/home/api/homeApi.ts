import { apiClient, type Schema } from '@/api';

type PageInfo = Schema<'PageInfo'>;

/** The lists Home counts, by their API path (`/api/v1/<resource>`). */
export type CountedResource = 'users' | 'departments' | 'employees';

/** Home's figures. Used only through this feature's query hooks (Rule §8). */
export const homeApi = {
  /** How many active records a list holds: one row and `page.total` (API_CONVENTIONS §8). */
  async activeCount(resource: CountedResource, signal?: AbortSignal): Promise<number | null> {
    const { data } = await apiClient.get<{ page: PageInfo }>(`/${resource}`, {
      params: { status: 'active', limit: 1, include_total: true },
      signal,
    });
    return data.page.total ?? null;
  },
};
