import { apiClient, ApiError, newIdempotencyKey } from '@/api';

import { removeEntry, saveEntry, type SyncEntry } from './syncEntries';
import { syncNow } from './syncRunner';
import { publishEntries } from './syncStore';

const AGAIN = { state: 'waiting', problem: null, attempts: 0, nextAttemptAt: 0 } as const;

/** Sends a refused change again, as it is. */
export async function sendAgain(entry: SyncEntry): Promise<void> {
  await saveEntry({ ...entry, ...AGAIN });
  await syncNow();
}

/** Gives a change up: what the API has stays. */
export async function discardEntry(entry: SyncEntry): Promise<void> {
  await removeEntry(entry.id);
  await publishEntries();
}

/**
 * Settles a conflict for this device's change: it is sent once more, based on the record as it
 * is now. Another key, because it isn't the same request any more.
 */
export async function sendMineAnyway(entry: SyncEntry): Promise<void> {
  const { data } = await apiClient.get<{ version?: unknown }>(entry.path, {
    headers: { 'X-Organization-ID': entry.organizationId },
  });
  if (typeof data.version !== 'number') {
    throw new ApiError({ kind: 'unexpected', code: 'invalid_response' });
  }
  const body = { ...entry.body, version: data.version };
  await saveEntry({ ...entry, ...AGAIN, body, key: newIdempotencyKey() });
  await syncNow();
}
