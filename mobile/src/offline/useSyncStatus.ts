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

export interface KeptChange {
  /** The last one that is still to be sent. */
  waiting: SyncEntry | null;
  /** One that wasn't accepted: the user decides about it first, under "Changes to send". */
  undecided: SyncEntry | null;
}

/** What this device still has of one record that is saved whole, by the path it is sent to. */
export function useKeptChange(lane: string, path: string): KeptChange {
  const waiting = useWaitingChanges(lane);
  const entries = useSyncStore((state) => state.entries);
  const organizationId = useAuthStore((state) => state.organizationId);
  return useMemo(
    () => ({
      waiting: waiting.filter((entry) => entry.path === path).at(-1) ?? null,
      undecided:
        entries.find(
          (entry) =>
            entry.path === path &&
            entry.organizationId === organizationId &&
            entry.state !== 'waiting',
        ) ?? null,
    }),
    [waiting, entries, organizationId, path],
  );
}

/** What this device still has of the parts of one record (`SyncChange.part`), by part: the last
 * change of each that hasn't arrived, even one that is on its way, and else one that wasn't
 * accepted. */
export function useKeptParts(path: string): ReadonlyMap<string, SyncEntry> {
  const entries = useSyncStore((state) => state.entries);
  const organizationId = useAuthStore((state) => state.organizationId);
  return useMemo(() => {
    const kept = new Map<string, SyncEntry>();
    const those = entries.filter(
      (entry) => entry.path === path && entry.organizationId === organizationId,
    );
    const refused = those.filter((entry) => entry.state !== 'waiting');
    const waiting = those.filter((entry) => entry.state === 'waiting');
    for (const entry of [...refused, ...waiting]) if (entry.part) kept.set(entry.part, entry);
    return kept;
  }, [entries, organizationId, path]);
}
