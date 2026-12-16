import { useMemo } from 'react';

import { useIsOnline } from '@/api';
import { useAuthStore } from '@/stores/authStore';

import type { SyncEntry } from './syncEntries';
import { useSyncStore } from './syncStore';

export interface SyncStatus {
  entries: readonly SyncEntry[];
  /** Still to be sent. One that is on its way for the first time doesn't count yet. */
  waiting: number;
  /** Refused, or in conflict: the user has to decide. */
  attention: number;
}

// One that is on its way for the first time isn't waiting yet.
const isWaiting = (entry: SyncEntry, online: boolean) =>
  entry.state === 'waiting' && (entry.attempts > 0 || !online);

/** What hasn't arrived yet of the changes made on this device. */
export function useSyncStatus(): SyncStatus {
  const entries = useSyncStore((state) => state.entries);
  const online = useIsOnline();
  const waiting = entries.filter((entry) => isWaiting(entry, online));
  const attention = entries.filter((entry) => entry.state !== 'waiting');
  return { entries, waiting: waiting.length, attention: attention.length };
}

/** The active organization's changes of one lane that are still to be sent, in the order they were
 * made: a screen shows them as if they had arrived, and says that they haven't. */
export function useWaitingChanges(lane: string): readonly SyncEntry[] {
  const entries = useSyncStore((state) => state.entries);
  const organizationId = useAuthStore((state) => state.organizationId);
  const online = useIsOnline();
  return useMemo(
    () =>
      entries.filter(
        (entry) =>
          entry.lane === lane &&
          entry.organizationId === organizationId &&
          isWaiting(entry, online),
      ),
    [entries, lane, organizationId, online],
  );
}
