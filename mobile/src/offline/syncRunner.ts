import { onlineManager } from '@tanstack/react-query';

import { apiClient, type ApiError, idempotencyHeaders, queryClient, toApiError } from '@/api';
import { useAuthStore } from '@/stores/authStore';
import { logger } from '@/utils/logger';

import { listEntries, removeEntry, saveEntry, type SyncEntry, type SyncMerge } from './syncEntries';
import { afterFailure, nextToSend, outcomeOf, rebased } from './syncOutcome';
import { publishEntries } from './syncStore';

// Shorter than other requests: sending again costs nothing, as the key makes it count once.
const SEND_TIMEOUT_MS = 15_000;

let last: Promise<void> = Promise.resolve();
let timer: ReturnType<typeof setTimeout> | null = null;

/** Whoever waits for one change on the screen hears what came of it. */
export const watchers = new Map<string, (result: 'sent' | ApiError) => void>();

function canSend(): boolean {
  const { status, upgradeRequired } = useAuthStore.getState();
  return status === 'signedIn' && !upgradeRequired && onlineManager.isOnline();
}

/** Sends one change, for the organization it was made in, and returns what the API says to it. */
export async function transmit(entry: SyncEntry): Promise<unknown> {
  const { data } = await apiClient.request<unknown>({
    method: entry.method,
    url: entry.path,
    data: entry.body,
    timeout: SEND_TIMEOUT_MS,
    headers: { ...idempotencyHeaders(entry.key), 'X-Organization-ID': entry.organizationId },
  });
  // The cache is the active organization's.
  if (entry.organizationId === useAuthStore.getState().organizationId) {
    for (const queryKey of entry.answers ?? []) queryClient.setQueryData(queryKey, data);
    for (const merge of entry.merges ?? []) mergeInto(merge);
  }
  refresh(entry);
  return data;
}

function refresh(entry: SyncEntry): void {
  for (const queryKey of entry.refreshes) void queryClient.invalidateQueries({ queryKey });
}

function mergeInto({ queryKey, id, values }: SyncMerge): void {
  // A list on its way may have been read before this change arrived: it is asked for again.
  const refetchType = queryClient.isFetching({ queryKey }) > 0 ? 'active' : 'none';
  queryClient.setQueryData<{ id: string }[]>(queryKey, (items) =>
    items?.map((item) => (item.id === id ? { ...item, ...values } : item)),
  );
  void queryClient.invalidateQueries({ queryKey, refetchType });
}

async function attempt(entry: SyncEntry, held: Set<string>): Promise<'go_on' | 'stop'> {
  let answer: unknown;
  try {
    answer = await transmit(entry);
  } catch (caught) {
    const error = toApiError(caught);
    const outcome = outcomeOf(error);
    await saveEntry(afterFailure(entry, error, Date.now()));
    // The record isn't what this device took it for: shown as it is, to decide by.
    if (error.status === 409) refresh(entry);
    if (outcome === 'conflict' || outcome === 'refused') watchers.get(entry.id)?.(error);
    else held.add(entry.lane);
    return outcome === 'unreachable' ? 'stop' : 'go_on';
  }
  for (const next of rebased(await listEntries(), entry, answer)) await saveEntry(next);
  await removeEntry(entry.id);
  watchers.get(entry.id)?.('sent');
  return 'go_on';
}

async function pass(everything: boolean): Promise<void> {
  stopTimer();
  const held = new Set<string>();
  const tried = new Set<string>();
  try {
    while (canSend()) {
      const now = everything ? Infinity : Date.now();
      const entry = nextToSend(await listEntries(), now, held);
      // Each at most once, so whatever goes wrong here can't send without end.
      if (!entry || tried.has(entry.id)) break;
      tried.add(entry.id);
      if ((await attempt(entry, held)) === 'stop') break;
      await publishEntries();
    }
    await publishEntries();
    await planNext();
  } catch {
    logger.warn('offline.sync_failed');
  }
}

// Without a network, reconnecting starts the next pass.
async function planNext(): Promise<void> {
  const waiting = (await listEntries()).filter((entry) => entry.state === 'waiting');
  if (waiting.length === 0 || !canSend()) return;
  const next = Math.min(...waiting.map((entry) => entry.nextAttemptAt));
  timer = setTimeout(() => void syncDue(), Math.max(next - Date.now(), 1000));
}

export function stopTimer(): void {
  if (timer) clearTimeout(timer);
  timer = null;
}

// One pass at a time; one asked for during another follows it, so no change is missed.
function queuePass(everything: boolean): Promise<void> {
  last = last.then(() => pass(everything));
  return last;
}

/** Sends what is waiting, whatever its next attempt: the user acts, or the network is back. */
export function syncNow(): Promise<void> {
  return queuePass(true);
}

/** Sends what is due. */
export function syncDue(): Promise<void> {
  return queuePass(false);
}
