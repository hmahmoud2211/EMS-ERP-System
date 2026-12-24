import { ApiError, type ApiErrorKind } from '@/api';

import type { SyncEntry, SyncState } from '../syncEntries';
import { afterFailure, nextToSend, outcomeOf, rebased, replaces } from '../syncOutcome';

const failure = (status: number, code: string, retryAfterSeconds?: number) =>
  new ApiError({ kind: 'response', status, code, retryAfterSeconds });
const lost = (kind: ApiErrorKind) => new ApiError({ kind, code: kind });

function entry(id: string, overrides: Partial<SyncEntry> = {}): SyncEntry {
  return {
    title: 'actions.save',
    lane: 'visits',
    method: 'POST',
    path: '/visits',
    body: {},
    refreshes: [],
    id,
    key: `key-${id}`,
    organizationId: 'org-1',
    madeAt: 0,
    attempts: 0,
    nextAttemptAt: 0,
    state: 'waiting',
    problem: null,
    ...overrides,
  };
}

describe('what a failed attempt means', () => {
  it.each([
    [lost('network'), 'unreachable'],
    [lost('timeout'), 'unreachable'],
    [lost('cancelled'), 'later'],
    [failure(500, 'internal_error'), 'later'],
    [failure(503, 'service_unavailable'), 'later'],
    [failure(429, 'rate_limited'), 'later'],
    [failure(401, 'authentication_required'), 'later'],
    [failure(426, 'client_upgrade_required'), 'later'],
    [failure(409, 'request_in_progress'), 'later'],
    [failure(403, 'password_change_required'), 'later'],
    [failure(403, 'mfa_enrollment_required'), 'later'],
    [failure(409, 'version_conflict'), 'conflict'],
    [failure(409, 'attendance.already_checked_in'), 'refused'],
    [failure(403, 'permission_denied'), 'refused'],
    [failure(422, 'validation_error'), 'refused'],
    [lost('unexpected'), 'refused'],
  ])('%s is %s', (error, outcome) => {
    expect(outcomeOf(error)).toBe(outcome);
  });

  it('waits longer each time, and never more than a quarter of an hour', () => {
    const waits = [0, 1, 2, 4, 5, 20].map(
      (attempts) => afterFailure(entry('a', { attempts }), lost('network'), 1000).nextAttemptAt,
    );
    expect(waits.map((at) => (at - 1000) / 1000)).toEqual([30, 60, 120, 480, 900, 900]);
  });

  it('waits as long as the server asks', () => {
    const { nextAttemptAt, attempts, state } = afterFailure(
      entry('a'),
      failure(429, 'rate_limited', 300),
      0,
    );
    expect([nextAttemptAt, attempts, state]).toEqual([300_000, 1, 'waiting']);
    expect(afterFailure(entry('a'), failure(429, 'rate_limited', 1), 0).nextAttemptAt).toBe(30_000);
  });

  it("keeps the API's words about what it refused", () => {
    const refused = new ApiError({
      kind: 'response',
      status: 409,
      code: 'visits.closed',
      serverMessage: 'The visit is closed.',
    });
    expect(afterFailure(entry('a'), refused, 0)).toMatchObject({
      state: 'refused',
      problem: { code: 'visits.closed', message: 'The visit is closed.' },
    });
  });
});

describe('a record that is saved whole', () => {
  const draft = (id: string, overrides: Partial<SyncEntry> = {}) =>
    entry(id, { method: 'PUT', path: '/weeks/1', body: { version: 3 }, ...overrides });
  const first = draft('a');

  it('is replaced by a later draft of it, and by nothing else', () => {
    expect(replaces(draft('b'), first)).toBe(true);
    expect(replaces(first, first)).toBe(false);
    expect(replaces(draft('b', { method: 'POST' }), first)).toBe(false);
    expect(replaces(draft('b'), draft('a', { method: 'POST' }))).toBe(false);
    expect(replaces(draft('b', { path: '/weeks/2' }), first)).toBe(false);
    expect(replaces(draft('b', { organizationId: 'org-2' }), first)).toBe(false);
  });

  it('or a part of one, which only the same part takes the place of', () => {
    const line = draft('a', { part: 'line-1' });
    expect(replaces(draft('b', { part: 'line-1' }), line)).toBe(true);
    expect(replaces(draft('b', { part: 'line-2' }), line)).toBe(false);
    expect(replaces(draft('b'), line)).toBe(false);
  });

  it('stays while the user has to decide about it', () => {
    expect(replaces(draft('b'), draft('a', { state: 'conflict' }))).toBe(false);
    expect(replaces(draft('b'), draft('a', { state: 'refused' }))).toBe(false);
  });

  it('takes the new version only where it was based on the same one', () => {
    const entries = [first, draft('b'), draft('c', { body: { version: 1 } })];
    const after = rebased(entries, first, { version: 4 });
    expect(after.map(({ id, body }) => [id, body.version])).toEqual([['b', 4]]);
  });
});

describe('the next change to send', () => {
  const next = (entries: SyncEntry[], now = 10, held: string[] = []) =>
    nextToSend(entries, now, new Set(held))?.id ?? null;
  const decided = (state: SyncState) => entry(state, { state });

  it('is the oldest', () => {
    expect(next([entry('a'), entry('b')])).toBe('a');
    expect(next([])).toBeNull();
  });

  it('never overtakes one before it in its lane', () => {
    const waits = entry('a', { nextAttemptAt: 11 });
    expect(next([waits, entry('b')])).toBeNull();
    expect(next([waits, entry('b', { lane: 'reports' })])).toBe('b');
    expect(next([waits, entry('b')], 11)).toBe('a');
  });

  it('passes over what the user has to decide about, and lanes that are held', () => {
    expect(next([decided('refused'), decided('conflict'), entry('c')])).toBe('c');
    expect(next([entry('a'), entry('b', { lane: 'reports' })], 10, ['visits'])).toBe('b');
  });
});
