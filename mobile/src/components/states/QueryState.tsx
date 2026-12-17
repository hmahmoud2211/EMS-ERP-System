import type { UseQueryResult } from '@tanstack/react-query';

import { ErrorState } from './ErrorState';
import { OfflineState } from './OfflineState';
import { RecordSkeleton } from './RecordSkeleton';

export interface QueryStateProps {
  query: Pick<UseQueryResult<unknown>, 'isPending' | 'fetchStatus' | 'error' | 'refetch'>;
}

/**
 * What a screen shows until its record arrives (Rule §19): offline, the API's error with Retry,
 * or its shape while it loads. A screen renders it while its query has no data.
 */
export function QueryState({ query }: QueryStateProps) {
  if (query.isPending && query.fetchStatus === 'paused') return <OfflineState />;
  if (query.error) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  return <RecordSkeleton />;
}
