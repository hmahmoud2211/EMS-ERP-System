import { QueryClient } from '@tanstack/react-query';

import { isApiError } from './errors';

const MAX_QUERY_RETRIES = 2;
const STALE_TIME_MS = 30_000;

/**
 * Whether a failed read is worth another try: only when the network or the server failed, and
 * never for an answer about the request itself (4xx).
 */
export function shouldRetryQuery(failureCount: number, error: unknown): boolean {
  if (failureCount >= MAX_QUERY_RETRIES || !isApiError(error)) return false;
  if (error.kind === 'network' || error.kind === 'timeout') return true;
  return error.kind === 'response' && error.status !== null && error.status >= 500;
}

/**
 * The app's query client (Rule §7). Writes are never retried on their own: a write may retry
 * only with an idempotency key, and its hook opts in (Rule §9). Offline, reads pause and resume
 * on reconnecting, while writes fail at once: a write sent later, unseen, could surprise the
 * user, and offline queues come only with approved offline workflows (Rule §21).
 */
export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: shouldRetryQuery, staleTime: STALE_TIME_MS },
      mutations: { retry: false, networkMode: 'always' },
    },
  });
}

/** The app's one cache: the session clears it on sign-out and on a change of organization. */
export const queryClient = createQueryClient();
