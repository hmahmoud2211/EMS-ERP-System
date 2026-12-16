import { ORG_ID } from '@tests/utils/bootstrap';
import { storedRows } from '@tests/utils/fakeSqlite';
import { signedInDevice } from '@tests/utils/offline';

import Constants from 'expo-constants';

import { ApiError, queryClient } from '@/api';
import { useAuthStore } from '@/stores/authStore';

import { CACHED_DAYS } from '../cachedQueries';
import { endOffline, resumeOffline } from '../lifecycle';
import { isKept, KEPT_OFFLINE, keepQueries } from '../queryKeeper';

jest.mock('expo-constants', () => ({
  __esModule: true,
  default: { expoConfig: { name: 'EMS ERP', version: '1.0.0' } },
}));

const DAY_MS = 24 * 60 * 60_000;
const NOW = new Date('2026-12-16T08:00:00Z').getTime();
const KEY = ['visits', 'mine'];

let stop: () => void;

const settle = () => new Promise((resolve) => setTimeout(resolve, 5));

async function fetched(queryKey: string[], data: unknown, options: object = KEPT_OFFLINE) {
  await queryClient.fetchQuery({ queryKey, queryFn: () => data, staleTime: 0, ...options });
  await settle();
}

/** The device after the app was opened again, at a later moment. */
async function reopened(organizationId = ORG_ID): Promise<void> {
  queryClient.clear();
  await resumeOffline(organizationId);
}

beforeEach(async () => {
  jest.useFakeTimers({ now: NOW, doNotFake: ['setTimeout', 'queueMicrotask', 'nextTick'] });
  Constants.expoConfig!.version = '1.0.0';
  await endOffline();
  signedInDevice();
  await resumeOffline(ORG_ID);
  stop = keepQueries();
});

afterEach(() => {
  stop();
  jest.useRealTimers();
});

describe('keeping answers for offline use', () => {
  it('keeps only what is marked for it', async () => {
    await fetched(KEY, [{ id: 'v1' }]);
    await fetched(['salaries'], [{ amount: '1.00' }], {});

    expect(storedRows('cached_queries')).toHaveLength(1);
    expect(storedRows('cached_queries')[0]).toMatchObject({
      organization_id: ORG_ID,
      query_key: JSON.stringify(KEY),
      data: JSON.stringify([{ id: 'v1' }]),
      saved_at: NOW,
    });
  });

  it('brings an answer back, as old as it is', async () => {
    await fetched(KEY, [{ id: 'v1' }]);
    jest.setSystemTime(NOW + DAY_MS);
    await reopened();

    expect(queryClient.getQueryData(KEY)).toEqual([{ id: 'v1' }]);
    expect(queryClient.getQueryState(KEY)!.dataUpdatedAt).toBe(NOW);
    expect(isKept(KEY)).toBe(true);
    expect(isKept(['visits', 'other'])).toBe(false);
  });

  it('keeps the latest answer', async () => {
    await fetched(KEY, 'first');
    jest.setSystemTime(NOW + 1000);
    await fetched(KEY, 'second');
    await reopened();
    expect(queryClient.getQueryData(KEY)).toBe('second');
  });

  it('keeps an answer put into the cache once a screen that marks it shows it', async () => {
    queryClient.setQueryData(KEY, 'given');
    await settle();
    expect(storedRows('cached_queries')).toHaveLength(0);
    const { QueryObserver } =
      jest.requireActual<typeof import('@tanstack/react-query')>('@tanstack/react-query');
    const observer = new QueryObserver(queryClient, {
      queryKey: KEY,
      staleTime: Infinity,
      ...KEPT_OFFLINE,
    });
    const leave = observer.subscribe(() => undefined);
    await settle();
    leave();
    expect(storedRows('cached_queries')).toHaveLength(1);
  });

  it("doesn't show one organization's answers in another", async () => {
    await fetched(KEY, 'ours');
    await reopened('00000000-0000-4000-8000-000000000002');
    expect(queryClient.getQueryData(KEY)).toBeUndefined();
    await reopened();
    expect(queryClient.getQueryData(KEY)).toBe('ours');
  });

  it.each([
    [CACHED_DAYS, true],
    [CACHED_DAYS + 1, false],
    [-2, false],
  ])('after %i days, keeps it: %s', async (days, there) => {
    await fetched(KEY, 'old');
    jest.setSystemTime(NOW + days * DAY_MS);
    await reopened();
    expect(isKept(KEY)).toBe(there);
    expect(storedRows('cached_queries')).toHaveLength(there ? 1 : 0);
  });

  it('starts without the answers another version of the app kept', async () => {
    await fetched(KEY, 'old shape');
    Constants.expoConfig!.version = '1.1.0';
    await reopened();
    expect(isKept(KEY)).toBe(false);
  });

  it.each([403, 404])('forgets an answer the API refuses now (%i)', async (status) => {
    await fetched(KEY, 'mine');
    const refusal = new ApiError({ kind: 'response', code: 'refused', status });
    const ask = { queryKey: KEY, queryFn: () => Promise.reject(refusal), ...KEPT_OFFLINE };
    await expect(queryClient.fetchQuery({ ...ask, retry: false, staleTime: 0 })).rejects.toBe(
      refusal,
    );
    await settle();
    expect(storedRows('cached_queries')).toHaveLength(0);
  });

  it('keeps it when the API only could not be reached', async () => {
    await fetched(KEY, 'mine');
    const lost = new ApiError({ kind: 'network', code: 'network_error' });
    const ask = { queryKey: KEY, queryFn: () => Promise.reject(lost), ...KEPT_OFFLINE };
    await expect(queryClient.fetchQuery({ ...ask, retry: false, staleTime: 0 })).rejects.toBe(lost);
    await settle();
    expect(storedRows('cached_queries')).toHaveLength(1);
  });

  it('keeps nothing before an organization is chosen, or after the session', async () => {
    useAuthStore.setState({ organizationId: null });
    await fetched(KEY, 'whose?');
    expect(storedRows('cached_queries')).toHaveLength(0);

    useAuthStore.setState({ organizationId: ORG_ID });
    await endOffline();
    await fetched(['visits', 'later'], 'late');
    await resumeOffline(ORG_ID);
    expect(storedRows('cached_queries')).toHaveLength(0);
  });
});
