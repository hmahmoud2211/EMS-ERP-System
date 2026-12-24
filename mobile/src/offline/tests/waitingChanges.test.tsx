import { onlineManager } from '@tanstack/react-query';
import { act, renderHook } from '@testing-library/react-native';
import { ORG_ID } from '@tests/utils/bootstrap';
import { answerApi } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { signedInDevice, syntheticChange } from '@tests/utils/offline';

import { queryClient } from '@/api';
import { useAuthStore } from '@/stores/authStore';

import { endOffline, resumeOffline } from '../lifecycle';
import { sendOrKeep } from '../sendOrKeep';
import { stopTimer, syncNow } from '../syncRunner';
import { useSyncStore } from '../syncStore';
import { useKeptChange, useKeptParts, useWaitingChanges } from '../useSyncStatus';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

beforeEach(async () => {
  await endOffline();
  signedInDevice();
  await resumeOffline(ORG_ID);
  answerApi(() => ({ status: 201, data: {} }));
});
afterEach(() => stopTimer());

describe('the changes of a lane that wait', () => {
  it('are those of the active organization, in their order, until they are sent', async () => {
    const { result } = await renderHook(() => useWaitingChanges('visits'));
    const paths = () => result.current.map(({ path }) => path);
    await act(async () => {
      onlineManager.setOnline(false);
      await sendOrKeep(syntheticChange({ path: '/visits/1' }));
      await sendOrKeep(syntheticChange({ path: '/other', lane: 'other' }));
      await sendOrKeep(syntheticChange({ path: '/visits/2' }));
    });
    expect(paths()).toEqual(['/visits/1', '/visits/2']);

    await act(async () => useAuthStore.setState({ organizationId: 'another' }));
    expect(paths()).toEqual([]);
    await act(async () => useAuthStore.setState({ organizationId: ORG_ID }));
    expect(paths()).toHaveLength(2);

    await act(async () => {
      onlineManager.setOnline(true);
      await syncNow();
    });
    expect(paths()).toEqual([]);
  });

  it('doesn’t count one that is on its way for the first time', async () => {
    const { result } = await renderHook(() => useWaitingChanges('visits'));
    let onTheWay = -1;
    let arrive = () => {};
    answerApi(async () => {
      await new Promise<void>((resolve) => {
        arrive = resolve;
      });
      return { status: 201, data: {} };
    });
    await act(async () => {
      const sending = sendOrKeep(syntheticChange());
      await new Promise((resolve) => setTimeout(resolve, 20));
      onTheWay = result.current.length;
      arrive();
      await sending;
    });
    expect(onTheWay).toBe(0);
  });
});

describe('what is kept of one record', () => {
  const WEEK = '/weeks/1';
  const draft = (version: number, path = WEEK) =>
    syntheticChange({ method: 'PUT', path, body: { version } });

  it('is its last draft, until it arrives', async () => {
    const { result } = await renderHook(() => useKeptChange('visits', WEEK));
    expect(result.current).toEqual({ waiting: null, undecided: null });
    await act(async () => {
      onlineManager.setOnline(false);
      await sendOrKeep(draft(1));
      await sendOrKeep(draft(5, '/weeks/2'));
    });
    expect(result.current).toMatchObject({ waiting: { body: { version: 1 } }, undecided: null });
    await act(async () => {
      onlineManager.setOnline(true);
      await syncNow();
    });
    expect(result.current).toEqual({ waiting: null, undecided: null });
  });

  it('is the later of two, until the earlier one is gone', async () => {
    const { result } = await renderHook(() => useKeptChange('visits', WEEK));
    await act(async () => {
      onlineManager.setOnline(false);
      await sendOrKeep(draft(1));
      const [first] = useSyncStore.getState().entries;
      const second = { ...first!, id: 'second', body: { version: 2 } };
      useSyncStore.setState({ entries: [first!, second] });
    });
    expect(result.current.waiting?.id).toBe('second');
  });

  it('is for the user to decide once it was refused', async () => {
    const { result } = await renderHook(() => useKeptChange('visits', WEEK));
    await act(async () => {
      onlineManager.setOnline(false);
      await sendOrKeep(draft(1));
      answerApi(() => ({ status: 409, data: envelope('version_conflict') }));
      onlineManager.setOnline(true);
      await syncNow();
    });
    expect(result.current).toMatchObject({ waiting: null, undecided: { state: 'conflict' } });
    await act(async () => useAuthStore.setState({ organizationId: 'another' }));
    expect(result.current.undecided).toBeNull();
  });
});

describe('the parts of a record that this device still has', () => {
  const line = (part: string, quantity: string) =>
    syntheticChange({ method: 'PUT', path: '/counts/1/lines', part, body: { quantity } });

  it('are the last change of each, and one that was not accepted only without a newer', async () => {
    const { result } = await renderHook(() => useKeptParts('/counts/1/lines'));
    const kept = () =>
      [...result.current].map(([part, { state, body }]) => [part, state, body.quantity]);
    await act(async () => {
      onlineManager.setOnline(false);
      await sendOrKeep(line('a', '1'));
      await sendOrKeep(line('b', '2'));
      await sendOrKeep(line('a', '3'));
      await sendOrKeep(syntheticChange({ path: '/counts/1/lines' }));
    });
    expect(kept()).toEqual([
      ['b', 'waiting', '2'],
      ['a', 'waiting', '3'],
    ]);

    answerApi(() => ({ status: 409, data: envelope('invalid_state_transition') }));
    await act(async () => {
      onlineManager.setOnline(true);
      await syncNow();
    });
    expect(kept().map(([part, state]) => [part, state])).toEqual([
      ['b', 'refused'],
      ['a', 'refused'],
    ]);

    await act(async () => {
      onlineManager.setOnline(false);
      await sendOrKeep(line('a', '4'));
    });
    expect(kept()).toEqual(expect.arrayContaining([['a', 'waiting', '4']]));
  });

  it('are still shown on their way, and are in the cached list once they arrived', async () => {
    const queryKey = ['count-lines', '1'];
    queryClient.setQueryData(queryKey, [
      { id: 'a', quantity: null },
      { id: 'b', quantity: null },
    ]);
    const { result } = await renderHook(() => useKeptParts('/counts/1/lines'));
    let onTheWay = -1;
    let arrive = () => {};
    answerApi(async () => {
      await new Promise<void>((resolve) => {
        arrive = resolve;
      });
      return { status: 200, data: {} };
    });
    await act(async () => {
      const merges = [{ queryKey, id: 'a', values: { quantity: '4' } }];
      const sending = sendOrKeep({ ...line('a', '4'), merges });
      await new Promise((resolve) => setTimeout(resolve, 20));
      onTheWay = result.current.size;
      arrive();
      await sending;
    });
    expect(onTheWay).toBe(1);
    expect(result.current.size).toBe(0);
    expect(queryClient.getQueryData(queryKey)).toEqual([
      { id: 'a', quantity: '4' },
      { id: 'b', quantity: null },
    ]);
    expect(queryClient.getQueryState(queryKey)?.isInvalidated).toBe(true);
  });
});
