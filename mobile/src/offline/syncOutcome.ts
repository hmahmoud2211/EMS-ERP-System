import type { ApiError } from '@/api';

import type { SyncEntry } from './syncEntries';

const FIRST_WAIT_MS = 30_000;
const LONGEST_WAIT_MS = 15 * 60_000;

/**
 * - `unreachable`: nothing answers, so nothing else is tried now.
 * - `later`: this one can work later, and those after it in its lane wait for it.
 * - `conflict`, `refused`: the user decides; the rest goes on.
 */
export type SyncOutcome = 'unreachable' | 'later' | 'conflict' | 'refused';

// Answers about the session, the app, or the moment, and not about the change itself.
const LATER_STATUSES = new Set([401, 408, 425, 426, 429]);
const LATER_CODES = new Set([
  'request_in_progress',
  'password_change_required',
  'mfa_enrollment_required',
]);

/** What a failed attempt to send a change means for it. */
export function outcomeOf(error: ApiError): SyncOutcome {
  if (error.kind === 'network' || error.kind === 'timeout') return 'unreachable';
  if (error.kind === 'cancelled') return 'later';
  const status = error.status ?? 0;
  if (status >= 500 || LATER_STATUSES.has(status) || LATER_CODES.has(error.code)) return 'later';
  return error.code === 'version_conflict' ? 'conflict' : 'refused';
}

/** The entry after an attempt that didn't work: when to try again, or what to tell the user. */
export function afterFailure(entry: SyncEntry, error: ApiError, now: number): SyncEntry {
  const outcome = outcomeOf(error);
  const attempts = entry.attempts + 1;
  if (outcome === 'conflict' || outcome === 'refused') {
    const problem = { code: error.code, message: error.serverMessage };
    return { ...entry, attempts, state: outcome, problem };
  }
  const wait = Math.min(FIRST_WAIT_MS * 2 ** entry.attempts, LONGEST_WAIT_MS);
  const asked = (error.retryAfterSeconds ?? 0) * 1000;
  return { ...entry, attempts, nextAttemptAt: now + Math.max(wait, asked) };
}

const isSameRecord = (one: SyncEntry, other: SyncEntry) =>
  one.path === other.path && one.part === other.part && one.organizationId === other.organizationId;

/** Whether a change takes the place of an earlier one that still waits: both are the whole record,
 * or the same part of it. */
export function replaces(later: SyncEntry, earlier: SyncEntry): boolean {
  return (
    later.method === 'PUT' &&
    earlier.method === 'PUT' &&
    earlier.state === 'waiting' &&
    earlier.id !== later.id &&
    isSameRecord(later, earlier)
  );
}

/**
 * The changes made on top of one that has just arrived, such as the next draft of a week. They
 * were based on the version it was based on, and are based on what came of it now.
 */
export function rebased(
  entries: readonly SyncEntry[],
  arrived: SyncEntry,
  answer: unknown,
): SyncEntry[] {
  const version = (answer as { version?: unknown } | null)?.version;
  if (arrived.method !== 'PUT' || typeof version !== 'number') return [];
  return entries
    .filter((entry) => replaces(entry, arrived) && entry.body.version === arrived.body.version)
    .map((entry) => ({ ...entry, body: { ...entry.body, version } }));
}

/**
 * The next change to send: the oldest of a lane, unless it waits for its next attempt. Lanes in
 * `held` are passed over, and a lane that waits is added to them.
 */
export function nextToSend(
  entries: readonly SyncEntry[],
  now: number,
  held: Set<string>,
): SyncEntry | null {
  for (const entry of entries) {
    if (entry.state !== 'waiting' || held.has(entry.lane)) continue;
    if (entry.nextAttemptAt <= now) return entry;
    held.add(entry.lane);
  }
  return null;
}
