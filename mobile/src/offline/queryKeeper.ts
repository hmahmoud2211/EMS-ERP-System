import type { Query, QueryKey } from '@tanstack/react-query';

import { isApiError, queryClient } from '@/api';
import { useAuthStore } from '@/stores/authStore';
import { logger } from '@/utils/logger';

import { dropCachedQuery, loadCachedQueries, saveCachedQuery } from './cachedQueries';

/**
 * Spread into a query's options: its answers are kept on the device, to be read without a
 * network. Only for approved offline workflows (Rule §21), and never for restricted data: a
 * salary, a national ID, or a bank account (SECURITY §11).
 */
export const KEPT_OFFLINE = { meta: { offline: true }, gcTime: Infinity } as const;

// The answer of each query that is already in the store, by when it came.
const inStore = new WeakMap<Query, number>();

// The user may no longer read it, or it is gone.
function isRefused(error: unknown): boolean {
  return isApiError(error) && (error.status === 403 || error.status === 404);
}

async function keep(query: Query, organizationId: string): Promise<void> {
  const { data, dataUpdatedAt, error, status } = query.state;
  try {
    if (isRefused(error)) {
      inStore.delete(query);
      await dropCachedQuery(organizationId, query.queryKey);
    } else if (status === 'success' && inStore.get(query) !== dataUpdatedAt) {
      inStore.set(query, dataUpdatedAt);
      await saveCachedQuery(organizationId, { key: query.queryKey, data, savedAt: dataUpdatedAt });
    }
  } catch {
    // The answer is on the screen; only the copy for later is missing.
    logger.warn('offline.keep_failed');
  }
}

/** Follows the query cache and keeps what was marked with `KEPT_OFFLINE`; returns the stop. */
export function keepQueries(): () => void {
  return queryClient.getQueryCache().subscribe((event) => {
    if (event.type !== 'updated' && event.type !== 'observerAdded') return;
    const { organizationId } = useAuthStore.getState();
    if (event.query.meta?.offline === true && organizationId) {
      void keep(event.query, organizationId);
    }
  });
}

/** Puts what was kept of an organization back into the query cache, as old as it is. */
export async function restoreQueries(organizationId: string): Promise<void> {
  const cache = queryClient.getQueryCache();
  for (const kept of await loadCachedQueries(organizationId, Date.now())) {
    const query = cache.build(queryClient, { queryKey: kept.key, gcTime: Infinity });
    query.setData(kept.data, { updatedAt: kept.savedAt, manual: true });
    inStore.set(query, kept.savedAt);
  }
}

/** Whether a query has an answer to show without asking the API. */
export function isKept(key: QueryKey): boolean {
  return queryClient.getQueryData(key) !== undefined;
}
