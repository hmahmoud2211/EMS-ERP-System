import { onlineManager } from '@tanstack/react-query';
import { act, renderHook } from '@testing-library/react-native';
import { ORG_ID } from '@tests/utils/bootstrap';
import { answerApi } from '@tests/utils/mockApi';
import { signedInDevice, syntheticChange } from '@tests/utils/offline';

import { useAuthStore } from '@/stores/authStore';

import { endOffline, resumeOffline } from '../lifecycle';
import { sendOrKeep } from '../sendOrKeep';
import { stopTimer, syncNow } from '../syncRunner';
import { useWaitingChanges } from '../useSyncStatus';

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
