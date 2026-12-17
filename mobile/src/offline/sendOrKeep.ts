import { ApiError, newIdempotencyKey } from '@/api';
import { useAuthStore } from '@/stores/authStore';

import {
  addEntry,
  listEntries,
  removeEntry,
  type SyncChange,
  type SyncEntry,
} from './syncEntries';
import { replaces } from './syncOutcome';
import { syncNow, transmit, watchers } from './syncRunner';
import { publishEntries } from './syncStore';

/** `sent`: the API has it. `kept`: it is on this device and goes as soon as it can. */
export type SendResult = 'sent' | 'kept';

function entryOf(change: SyncChange, organizationId: string): SyncEntry {
  return {
    ...change,
    id: newIdempotencyKey(),
    key: newIdempotencyKey(),
    organizationId,
    madeAt: Date.now(),
    attempts: 0,
    nextAttemptAt: 0,
    state: 'waiting',
    problem: null,
  };
}

/** Drops what a kept change takes the place of. Not before: one that is refused at once must not
 * take an earlier draft with it. */
async function dropReplaced(entry: SyncEntry): Promise<void> {
  for (const each of await listEntries()) if (replaces(entry, each)) await removeEntry(each.id);
  await publishEntries();
}

/**
 * Sends a change of an approved offline workflow (Rule §21), or keeps it to send later. It is
 * stored before it is sent, so closing the app loses nothing. What the API refuses at once is
 * thrown, like any other failed request, and isn't kept.
 */
export async function sendOrKeep(change: SyncChange): Promise<SendResult> {
  const { organizationId } = useAuthStore.getState();
  if (!organizationId) throw new ApiError({ kind: 'unexpected', code: 'unexpected_error' });
  const entry = entryOf(change, organizationId);
  if (!(await addEntry(entry))) {
    // This device can't keep anything, so it is sent now or not at all.
    await transmit(entry);
    return 'sent';
  }
  let result = 'kept' as SendResult | ApiError;
  watchers.set(entry.id, (answer) => {
    result = answer;
  });
  try {
    await publishEntries();
    await syncNow();
  } finally {
    watchers.delete(entry.id);
  }
  if (result === 'kept') await dropReplaced(entry);
  if (!(result instanceof ApiError)) return result;
  await removeEntry(entry.id);
  await publishEntries();
  throw result;
}
