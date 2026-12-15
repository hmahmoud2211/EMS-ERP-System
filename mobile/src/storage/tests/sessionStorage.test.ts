import * as SecureStore from 'expo-secure-store';

import { clearSession, loadSession, saveSession } from '../sessionStorage';

const stored = { refreshToken: 'refresh-1', sessionId: 'session-1', organizationId: null };

beforeEach(() => {
  (SecureStore as unknown as { __reset: () => void }).__reset();
  jest.clearAllMocks();
});

describe('the saved session', () => {
  it('round-trips through SecureStore, kept on this device only', async () => {
    await saveSession(stored);

    expect(await loadSession()).toEqual(stored);
    expect(SecureStore.setItemAsync).toHaveBeenCalledWith('ems.session', expect.any(String), {
      keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
    });
  });

  it('never saves the access token', async () => {
    await saveSession({ ...stored, accessToken: 'secret' } as typeof stored);

    expect(JSON.parse((await SecureStore.getItemAsync('ems.session')) ?? '')).toEqual(stored);
  });

  it.each([
    ['text that is not JSON', 'not-json'],
    ['a value of the wrong shape', JSON.stringify({ refreshToken: '' })],
  ])('wipes %s rather than trusting it', async (_case, raw) => {
    await SecureStore.setItemAsync('ems.session', raw);

    expect(await loadSession()).toBeNull();
    expect(await SecureStore.getItemAsync('ems.session')).toBeNull();
  });

  it('forgets the session', async () => {
    await saveSession(stored);
    await clearSession();

    expect(await loadSession()).toBeNull();
  });
});
