import { onlineManager } from '@tanstack/react-query';
import { ORG_ID } from '@tests/utils/bootstrap';
import { sqlite, storedRows } from '@tests/utils/fakeSqlite';
import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { signedInDevice, syntheticChange } from '@tests/utils/offline';

import { queryClient } from '@/api';
import { useAuthStore } from '@/stores/authStore';

import { endOffline, resumeOffline } from '../lifecycle';
import { sendOrKeep } from '../sendOrKeep';
import { discardEntry, sendAgain, sendMineAnyway } from '../syncDecisions';
import * as syncEntries from '../syncEntries';
import { stopTimer, syncDue, syncNow } from '../syncRunner';
import { useSyncStore } from '../syncStore';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const OK: MockAnswer = { status: 201, data: { id: 'v1' } };
const FAILS: MockAnswer = { status: 503, data: envelope('service_unavailable') };
const REFUSED: MockAnswer = {
  status: 409,
  data: envelope('visits.closed', 'The visit is closed.'),
};
const CONFLICT: MockAnswer = { status: 409, data: envelope('version_conflict') };

const entries = () => useSyncStore.getState().entries;
const states = () => entries().map((entry) => [entry.path, entry.state, entry.attempts]);
const sent = () => apiRequests.map((request) => request.url);
const keys = () => apiRequests.map((request) => request.headers.get('Idempotency-Key'));

/** Makes changes while there is no network. */
async function madeOffline(...changes: ReturnType<typeof syntheticChange>[]): Promise<void> {
  onlineManager.setOnline(false);
  for (const change of changes) await sendOrKeep(change);
  onlineManager.setOnline(true);
}

beforeEach(async () => {
  jest.spyOn(console, 'warn').mockImplementation(() => undefined);
  await endOffline();
  signedInDevice();
  await resumeOffline(ORG_ID);
  answerApi(() => OK);
});

afterEach(() => {
  stopTimer();
  jest.restoreAllMocks();
});

describe('a change of an offline workflow', () => {
  it('is sent at once when the API can be reached, and leaves nothing behind', async () => {
    const refetch = jest.spyOn(queryClient, 'invalidateQueries');
    await expect(sendOrKeep(syntheticChange())).resolves.toBe('sent');

    expect(apiRequests).toHaveLength(1);
    const [request] = apiRequests;
    expect([request!.method, request!.url]).toEqual(['post', '/visits']);
    expect(JSON.parse(String(request!.data))).toEqual({ note: 'synthetic' });
    expect(request!.headers.get('X-Organization-ID')).toBe(ORG_ID);
    expect(keys()[0]).toMatch(/^[0-9a-f-]{36}$/);
    expect(refetch).toHaveBeenCalledWith({ queryKey: ['visits'] });
    expect(entries()).toEqual([]);
    expect(storedRows('sync_entries')).toEqual([]);
  });

  it.each([
    ['is out of date', CONFLICT, [{ queryKey: ['visits'] }]],
    ['is in another state', REFUSED, [{ queryKey: ['visits'] }]],
    ["isn't valid", { status: 422, data: envelope('validation_error') }, []],
  ])('has the record read again when the API says that it %s', async (_, answer, read) => {
    const refetch = jest.spyOn(queryClient, 'invalidateQueries');
    answerApi(() => answer);
    await expect(sendOrKeep(syntheticChange())).rejects.toMatchObject({ status: answer.status });
    expect(refetch.mock.calls.map(([filters]) => filters)).toEqual(read);
  });

  it('is on the device before it is sent', async () => {
    let stored = 0;
    answerApi(() => {
      stored = storedRows('sync_entries').length;
      return OK;
    });
    await sendOrKeep(syntheticChange());
    expect(stored).toBe(1);
  });

  it('is kept without a network, and asks for none', async () => {
    onlineManager.setOnline(false);
    await expect(sendOrKeep(syntheticChange())).resolves.toBe('kept');
    expect(apiRequests).toHaveLength(0);
    expect(states()).toEqual([['/visits', 'waiting', 0]]);
  });

  it.each(['network-error', 'timeout'] as const)('is kept on a %s', async (failure) => {
    answerApi(() => failure);
    await expect(sendOrKeep(syntheticChange())).resolves.toBe('kept');
    expect(states()).toEqual([['/visits', 'waiting', 1]]);
  });

  it('is the same request, with the same key, when it is sent again', async () => {
    answerApi(() => 'network-error');
    await sendOrKeep(syntheticChange());
    const [key] = keys();
    const body: unknown = apiRequests[0]!.data;
    answerApi(() => OK);
    await syncNow();

    expect(keys()).toEqual([key]);
    expect(apiRequests[0]!.data).toBe(body);
    expect(entries()).toEqual([]);
  });

  it('is refused like any other request while the user waits, and not kept', async () => {
    answerApi(() => REFUSED);
    await expect(sendOrKeep(syntheticChange())).rejects.toMatchObject({
      code: 'visits.closed',
      serverMessage: 'The visit is closed.',
    });
    expect(storedRows('sync_entries')).toEqual([]);
    expect(entries()).toEqual([]);
  });

  it('is sent directly by a device that cannot keep anything', async () => {
    await endOffline();
    sqlite.cipher = false;
    await resumeOffline(ORG_ID);
    await expect(sendOrKeep(syntheticChange())).resolves.toBe('sent');
    answerApi(() => 'network-error');
    await expect(sendOrKeep(syntheticChange())).rejects.toMatchObject({ kind: 'network' });
    // Not even the table was made.
    expect(() => storedRows('sync_entries')).toThrow('no such table');
  });

  it('needs an organization', async () => {
    useAuthStore.setState({ organizationId: null });
    await expect(sendOrKeep(syntheticChange())).rejects.toMatchObject({ code: 'unexpected_error' });
    expect(apiRequests).toHaveLength(0);
  });
});

describe('sending what waits', () => {
  it('goes in the order it was made, for the organization it was made in', async () => {
    await madeOffline(syntheticChange({ path: '/a' }), syntheticChange({ path: '/b' }));
    useAuthStore.setState({ organizationId: 'org-2' });
    await syncNow();
    expect(sent()).toEqual(['/a', '/b']);
    expect(apiRequests.map((request) => request.headers.get('X-Organization-ID'))).toEqual([
      ORG_ID,
      ORG_ID,
    ]);
  });

  it('stops at the first that cannot reach the API', async () => {
    await madeOffline(
      syntheticChange({ path: '/a' }),
      syntheticChange({ path: '/b', lane: 'reports' }),
    );
    answerApi(() => 'network-error');
    await syncNow();
    expect(sent()).toEqual(['/a']);
    expect(states()).toEqual([
      ['/a', 'waiting', 1],
      ['/b', 'waiting', 0],
    ]);
  });

  it('holds only the lane of one the server has trouble with', async () => {
    await madeOffline(
      syntheticChange({ path: '/a' }),
      syntheticChange({ path: '/a2' }),
      syntheticChange({ path: '/b', lane: 'reports' }),
    );
    answerApi((config) => (config.url === '/a' ? FAILS : OK));
    await syncNow();
    expect(sent()).toEqual(['/a', '/b']);
    expect(states()).toEqual([
      ['/a', 'waiting', 1],
      ['/a2', 'waiting', 0],
    ]);
  });

  it('goes on after one that is refused, and keeps that one for the user', async () => {
    await madeOffline(syntheticChange({ path: '/a' }), syntheticChange({ path: '/b' }));
    answerApi((config) => (config.url === '/a' ? REFUSED : OK));
    await syncNow();
    expect(sent()).toEqual(['/a', '/b']);
    expect(entries()).toMatchObject([
      { path: '/a', state: 'refused', problem: { message: 'The visit is closed.' } },
    ]);
    await syncNow();
    expect(sent()).toHaveLength(2);
  });

  it('is due only after the wait, unless the user or the network starts it', async () => {
    answerApi(() => 'network-error');
    await sendOrKeep(syntheticChange());
    await syncDue();
    expect(apiRequests).toHaveLength(1);
    await syncNow();
    expect(apiRequests).toHaveLength(2);
  });

  it('tries again by itself when the wait is over', async () => {
    jest.useFakeTimers();
    try {
      answerApi(() => 'network-error');
      await sendOrKeep(syntheticChange());
      answerApi(() => OK);
      await jest.advanceTimersByTimeAsync(29_000);
      expect(apiRequests).toHaveLength(0);
      await jest.advanceTimersByTimeAsync(2_000);
      expect(apiRequests).toHaveLength(1);
      expect(entries()).toEqual([]);
    } finally {
      jest.useRealTimers();
    }
  });

  it('runs one pass at a time: nothing is sent twice', async () => {
    await madeOffline(syntheticChange());
    await Promise.all([syncNow(), syncNow(), syncDue()]);
    expect(apiRequests).toHaveLength(1);
  });

  it('sends nothing without end, even when its result cannot be stored', async () => {
    await madeOffline(syntheticChange());
    answerApi(() => REFUSED);
    jest.spyOn(syncEntries, 'saveEntry').mockResolvedValue(undefined);
    await syncNow();
    expect(apiRequests).toHaveLength(1);
  });

  it.each([
    ['signed out', { status: 'signedOut' }],
    ['locked', { status: 'locked' }],
    ['too old for the API', { upgradeRequired: true }],
  ] as const)('waits while the app is %s', async (_, state) => {
    await madeOffline(syntheticChange());
    useAuthStore.setState(state);
    await syncNow();
    useAuthStore.setState({ upgradeRequired: false });
    expect(apiRequests).toHaveLength(0);
  });

  it('is forgotten with the session, even when an answer comes later', async () => {
    let answer: (value: MockAnswer) => void = () => undefined;
    answerApi(() => new Promise<MockAnswer>((resolve) => (answer = resolve)));
    const sending = sendOrKeep(syntheticChange());
    while (apiRequests.length === 0) await Promise.resolve();
    await endOffline();
    answer(FAILS);
    await expect(sending).resolves.toBe('kept');
    expect(entries()).toEqual([]);
    await resumeOffline(ORG_ID);
    expect(entries()).toEqual([]);
  });
});

describe('a record that is saved whole', () => {
  const WEEK = '/weeks/1';
  const draft = (note: string, version: number | null = 1, path = WEEK) =>
    syntheticChange({ method: 'PUT', path, body: { note, version }, answers: [['week', path]] });
  const bodies = () => apiRequests.map((request) => JSON.parse(String(request.data)) as object);
  const saved = (version: number): MockAnswer => ({ status: 200, data: { version } });

  it('waits as its last draft only, whatever else waits', async () => {
    await madeOffline(
      syntheticChange({ path: WEEK }),
      draft('first'),
      draft('other', 4, '/weeks/2'),
      draft('second'),
    );
    expect(entries().map(({ method, path, body }) => [method, path, body.note])).toEqual([
      ['POST', WEEK, 'synthetic'],
      ['PUT', '/weeks/2', 'other'],
      ['PUT', WEEK, 'second'],
    ]);
    expect(storedRows('sync_entries')).toHaveLength(3);
  });

  it('keeps another organization’s draft of the same path', async () => {
    onlineManager.setOnline(false);
    await sendOrKeep(draft('ours'));
    useAuthStore.setState({ organizationId: 'org-2' });
    await sendOrKeep(draft('theirs'));
    expect(entries()).toHaveLength(2);
  });

  it('loses nothing of the earlier draft when the later one is refused', async () => {
    await madeOffline(draft('first'));
    // The server has trouble first, then takes the first draft and refuses the second.
    answerApi(() => FAILS);
    await syncNow();
    answerApi((config) =>
      String(config.data).includes('first') ? saved(2) : { ...REFUSED, status: 422 },
    );
    await expect(sendOrKeep(draft('second'))).rejects.toMatchObject({ status: 422 });
    expect(bodies()).toEqual([
      { note: 'first', version: 1 },
      { note: 'second', version: 2 },
    ]);
    expect(entries()).toEqual([]);
  });

  it('loses nothing of one that waits in another lane when it is refused', async () => {
    await madeOffline(draft('first'));
    answerApi(({ data }) => (String(data).includes('first') ? FAILS : { ...REFUSED, status: 422 }));
    await expect(sendOrKeep({ ...draft('second'), lane: 'other' })).rejects.toMatchObject({
      status: 422,
    });
    expect(entries().map(({ body }) => body.note)).toEqual(['first']);
  });

  it('goes after the one before it, on what came of that', async () => {
    await madeOffline(draft('first', null));
    answerApi(() => saved(1));
    await expect(sendOrKeep(draft('second', null))).resolves.toBe('sent');
    expect(bodies()).toEqual([
      { note: 'first', version: null },
      { note: 'second', version: 1 },
    ]);
  });

  it('stays based on what it was when something else arrives', async () => {
    await madeOffline(
      syntheticChange({ path: WEEK, body: { version: 3 } }),
      draft('other', 3, '/weeks/2'),
      draft('mine', 3),
    );
    answerApi(() => saved(9));
    await syncNow();
    expect(bodies().map((body) => (body as { version: number }).version)).toEqual([3, 3, 3]);
  });

  it('puts the answer where the record is read', async () => {
    queryClient.setQueryData(['week', WEEK], { version: 1 });
    answerApi(() => saved(2));
    await sendOrKeep(draft('mine'));
    expect(queryClient.getQueryData(['week', WEEK])).toEqual({ version: 2 });
  });

  it('keeps another organization’s answer out of this one’s cache', async () => {
    await madeOffline(draft('mine'));
    useAuthStore.setState({ organizationId: 'org-2' });
    answerApi(() => saved(2));
    await syncNow();
    expect(apiRequests).toHaveLength(1);
    expect(queryClient.getQueryData(['week', WEEK])).toBeUndefined();
  });
});

describe('what the user decides', () => {
  async function stuck(answer: MockAnswer): Promise<syncEntries.SyncEntry> {
    await madeOffline(syntheticChange({ path: '/visits/v1', body: { version: 3 } }));
    answerApi(() => answer);
    await syncNow();
    return entries()[0]!;
  }

  it('sends a refused change again, as it was', async () => {
    const entry = await stuck(REFUSED);
    const [key] = keys();
    answerApi(() => OK);
    await sendAgain(entry);
    expect(keys()).toEqual([key]);
    expect(entries()).toEqual([]);
  });

  it('gives a change up', async () => {
    await discardEntry(await stuck(REFUSED));
    expect(entries()).toEqual([]);
    expect(storedRows('sync_entries')).toEqual([]);
  });

  it('sends its own change over a conflict, based on the record as it is now', async () => {
    const entry = await stuck(CONFLICT);
    expect(entry).toMatchObject({ state: 'conflict', body: { version: 3 } });
    const [key] = keys();
    answerApi((config) => (config.method === 'get' ? { status: 200, data: { version: 5 } } : OK));
    await sendMineAnyway(entry);

    expect(apiRequests.map((request) => request.method)).toEqual(['get', 'post']);
    expect(JSON.parse(String(apiRequests[1]!.data))).toEqual({ note: 'synthetic', version: 5 });
    expect(keys()[1]).not.toBe(key);
    expect(entries()).toEqual([]);
  });

  it('leaves the conflict as it is when the record cannot be read', async () => {
    const entry = await stuck(CONFLICT);
    answerApi(() => ({ status: 200, data: {} }));
    await expect(sendMineAnyway(entry)).rejects.toMatchObject({ code: 'invalid_response' });
    expect(entries()).toMatchObject([{ state: 'conflict' }]);
  });
});
