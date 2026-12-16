import { useIsOnline } from '@/api';

import type { SyncEntry } from './syncEntries';
import { useSyncStore } from './syncStore';

export interface SyncStatus {
  entries: readonly SyncEntry[];
  /** Still to be sent. One that is on its way for the first time doesn't count yet. */
  waiting: number;
  /** Refused, or in conflict: the user has to decide. */
  attention: number;
}

/** What hasn't arrived yet of the changes made on this device. */
export function useSyncStatus(): SyncStatus {
  const entries = useSyncStore((state) => state.entries);
  const online = useIsOnline();
  const waiting = entries.filter(
    (entry) => entry.state === 'waiting' && (entry.attempts > 0 || !online),
  );
  const attention = entries.filter((entry) => entry.state !== 'waiting');
  return { entries, waiting: waiting.length, attention: attention.length };
}
