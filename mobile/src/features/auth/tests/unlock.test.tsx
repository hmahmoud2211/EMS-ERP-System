import { resetApp, settleApp, startApp } from '@tests/utils/appRouter';
import {
  LOCKED_SESSION,
  saveUnlockItem,
  setBiometrics,
  unlockItemSaved,
} from '@tests/utils/biometrics';
import { answerApi, apiRequests, requestsTo } from '@tests/utils/mockApi';
import * as SecureStore from 'expo-secure-store';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { loadSession, saveSession } from '@/storage/sessionStorage';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  jest.clearAllMocks();
  await resetApp();
  await saveSession(LOCKED_SESSION);
  await saveUnlockItem();
});

const FAILED = "It didn't unlock. Try again, or sign in with your password.";
const biometricReads = () =>
  jest
    .mocked(SecureStore.getItemAsync)
    .mock.calls.filter(([key, options]) => key === 'ems.unlock' && options?.requireAuthentication);

describe('biometric unlock at start', () => {
  it('waits locked, asking the API nothing, until the biometrics match', async () => {
    setBiometrics('cancel');
    const router = await startApp('/');

    expect(await screen.findByText(FAILED)).toBeOnTheScreen();
    expect(router.getPathname()).toBe('/unlock');
    expect(screen.getByRole('header', { name: 'Unlock to continue' })).toBeOnTheScreen();
    expect(apiRequests).toEqual([]);
    expect(biometricReads()[0]?.[1]).toMatchObject({
      authenticationPrompt: 'Unlock your session',
      keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
    });

    setBiometrics('match');
    await fireEvent.press(screen.getByRole('button', { name: 'Unlock' }));
    await waitFor(() => expect(router.getPathname()).toBe('/home'));
    expect(requestsTo('post', '/auth/refresh')).toHaveLength(1);
    expect(await loadSession()).toMatchObject({ biometricLock: true });
  });

  it('asks as soon as the app opens, and goes on to where it was opened', async () => {
    const router = await startApp('/');
    await waitFor(() => expect(router.getPathname()).toBe('/home'));
    expect(biometricReads()).toHaveLength(1);
  });

  it('keeps a link to a signed-in screen behind the lock', async () => {
    setBiometrics('cancel');
    const router = await startApp('/settings/security');
    expect(await screen.findByText(FAILED)).toBeOnTheScreen();
    expect(router.getPathname()).toBe('/unlock');
  });

  it('keeps sign-in behind the lock too, until the user chooses the password', async () => {
    setBiometrics('cancel');
    const router = await startApp('/login');
    expect(await screen.findByText(FAILED)).toBeOnTheScreen();
    expect(router.getPathname()).toBe('/unlock');
  });

  it('ends the session when the enrolled biometrics changed', async () => {
    setBiometrics('changed');
    const router = await startApp('/');

    expect(
      await screen.findByText(
        'The face or fingerprints on this device changed, so biometric unlock is off. Sign in with your password.',
      ),
    ).toBeOnTheScreen();
    expect(router.getPathname()).toBe('/login');
    expect(await loadSession()).toBeNull();
    expect(await unlockItemSaved()).toBe(false);
    expect(apiRequests).toEqual([]);
  });

  it('signs in with the password instead, forgetting the session without using it', async () => {
    setBiometrics('cancel');
    const router = await startApp('/');
    await screen.findByText(FAILED);
    await fireEvent.press(
      screen.getByRole('button', { name: 'Sign in with your password instead' }),
    );

    await waitFor(() => expect(router.getPathname()).toBe('/login'));
    // The user chose this: the sign-in screen explains nothing.
    expect(screen.queryByText('Your session ended. Sign in again.')).not.toBeOnTheScreen();
    expect(await loadSession()).toBeNull();
    expect(await unlockItemSaved()).toBe(false);
    expect(apiRequests).toEqual([]);
  });

  it('retries an out-of-reach API without asking for the biometrics again', async () => {
    answerApi(() => 'network-error');
    await startApp('/');
    const retry = await screen.findByRole('button', { name: 'Try again' });
    const tries = requestsTo('post', '/auth/refresh').length;
    await fireEvent.press(retry);

    await waitFor(() => expect(requestsTo('post', '/auth/refresh').length).toBeGreaterThan(tries));
    expect(biometricReads()).toHaveLength(1);
  });
});
