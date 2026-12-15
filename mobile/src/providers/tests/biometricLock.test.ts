import { syntheticTokens } from '@tests/utils/bootstrap';
import { answerApi, apiRequests } from '@tests/utils/mockApi';
import * as SecureStore from 'expo-secure-store';

import { api, queryClient } from '@/api';
import { loadSession, saveSession } from '@/storage/sessionStorage';
import { resetAuthState, useAuthStore } from '@/stores/authStore';

import { disableBiometricLock, enableBiometricLock, unlockSession } from '../biometricLock';
import { apiSession, endSession, restoreSession, startSession } from '../session';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const saved = { refreshToken: 'refresh-old', sessionId: 'session-1', organizationId: 'org-1' };
const locked = { ...saved, biometricLock: true };
const unlockItem = () => SecureStore.getItemAsync('ems.unlock');
let disconnect: () => void;

beforeEach(() => {
  (SecureStore as unknown as { __reset: () => void }).__reset();
  resetAuthState(null);
  useAuthStore.setState({ status: 'restoring', upgradeRequired: false });
  queryClient.clear();
  answerApi(() => ({ status: 200, data: syntheticTokens('access-2') }));
  disconnect = api.connect({ session: apiSession });
});

afterEach(() => disconnect());

describe('a session behind biometric unlock', () => {
  it('waits locked at start, its token unused', async () => {
    await saveSession(locked);
    await restoreSession();

    expect(useAuthStore.getState()).toMatchObject({
      status: 'locked',
      organizationId: 'org-1',
      biometricLock: true,
      accessToken: null,
    });
    expect(apiRequests).toHaveLength(0);
  });

  it('keeps the lock as its tokens rotate', async () => {
    await saveSession(locked);
    await apiSession.saveTokens(syntheticTokens('access-3'));
    expect(await loadSession()).toEqual({ ...locked, refreshToken: 'refresh-access-3' });
  });

  it('is only unlocked from the locked state', async () => {
    await saveSession(locked);
    useAuthStore.setState({ status: 'signedIn' });
    expect(await unlockSession('test')).toBe('failed');
    expect(apiRequests).toHaveLength(0);
  });
});

describe('the unlock item', () => {
  it('goes with the session that ends', async () => {
    await saveSession(saved);
    await enableBiometricLock('test');
    expect(await unlockItem()).not.toBeNull();

    await endSession('signed_out');
    expect(await unlockItem()).toBeNull();
    expect(useAuthStore.getState().biometricLock).toBe(false);
  });

  it('is dropped by a new sign-in, which starts unlocked', async () => {
    await saveSession(saved);
    await enableBiometricLock('test');
    await startSession(syntheticTokens('access-1'));

    expect(await unlockItem()).toBeNull();
    expect(await loadSession()).not.toHaveProperty('biometricLock');
    expect(useAuthStore.getState().biometricLock).toBe(false);
  });

  it('is replaced, never updated in place, which iOS would ask the biometrics for', async () => {
    await saveSession(saved);
    jest.clearAllMocks();
    await enableBiometricLock('test');

    const removed = jest.mocked(SecureStore.deleteItemAsync).mock;
    const written = jest.mocked(SecureStore.setItemAsync).mock;
    const deleteAt = removed.calls.findIndex(([key]) => key === 'ems.unlock');
    const writeAt = written.calls.findIndex(([key]) => key === 'ems.unlock');
    expect(removed.invocationCallOrder[deleteAt]).toBeLessThan(
      written.invocationCallOrder[writeAt] ?? 0,
    );
  });

  it('is not left behind when there is no session to lock', async () => {
    await enableBiometricLock('test');
    expect(await unlockItem()).toBeNull();
    expect(useAuthStore.getState().biometricLock).toBe(false);
  });

  it('is deleted after the session is unlocked for good', async () => {
    await saveSession(locked);
    await enableBiometricLock('test');
    await disableBiometricLock();

    expect(await loadSession()).toEqual(saved);
    expect(await unlockItem()).toBeNull();
  });
});
