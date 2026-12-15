import { apiWith, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import {
  LOCKED_SESSION,
  saveUnlockItem,
  setBiometrics,
  unlockItemSaved,
} from '@tests/utils/biometrics';
import { syntheticBootstrap } from '@tests/utils/bootstrap';
import { answerApi } from '@tests/utils/mockApi';
import * as LocalAuthentication from 'expo-local-authentication';
import { router as navigation } from 'expo-router';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';
import * as SecureStore from 'expo-secure-store';

import { loadSession, saveSession } from '@/storage/sessionStorage';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  jest.clearAllMocks();
  // Strong biometrics, unless a test changes the device.
  jest
    .mocked(LocalAuthentication.getEnrolledLevelAsync)
    .mockResolvedValue(LocalAuthentication.SecurityLevel.BIOMETRIC_STRONG);
});

const BIOMETRIC = 'Biometric unlock';

function withFlag(enabled: boolean) {
  const bootstrap = syntheticBootstrap({ feature_flags: { 'auth.biometric_unlock': enabled } });
  answerApi(apiWith({ '/me/bootstrap': { status: 200, data: bootstrap } }));
}

describe('turning biometric unlock on and off', () => {
  it('is confirmed with the biometrics, then locks the saved session', async () => {
    withFlag(true);
    await startApp('/settings/security');
    const toggle = await screen.findByRole('switch', { name: BIOMETRIC });
    expect(toggle).not.toBeChecked();
    expect(
      screen.getByHintText(
        'Asks for your face or fingerprint when the app starts. Your password always works instead.',
      ),
    ).toBeOnTheScreen();
    await fireEvent(toggle, 'valueChange', true);

    expect(await screen.findByText('Biometric unlock is on')).toBeOnTheScreen();
    expect(LocalAuthentication.authenticateAsync).toHaveBeenCalledWith({
      promptMessage: "Confirm it's you",
      cancelLabel: 'Cancel',
      disableDeviceFallback: true,
    });
    expect(SecureStore.setItemAsync).toHaveBeenCalledWith(
      'ems.unlock',
      'biometric',
      expect.objectContaining({ requireAuthentication: true }),
    );
    expect(await loadSession()).toMatchObject({ biometricLock: true });
    expect(screen.getByRole('switch', { name: BIOMETRIC })).toBeChecked();
  });

  it('turns off without a prompt, and the next start asks nothing', async () => {
    await saveSession(LOCKED_SESSION);
    await saveUnlockItem();
    withFlag(true);
    const router = await startApp('/');
    await waitFor(() => expect(router.getPathname()).toBe('/home'));
    await act(async () => navigation.push('/settings/security'));
    await fireEvent(await screen.findByRole('switch', { name: BIOMETRIC }), 'valueChange', false);

    expect(await screen.findByText('Biometric unlock is off')).toBeOnTheScreen();
    expect(await loadSession()).not.toHaveProperty('biometricLock');
    expect(await unlockItemSaved()).toBe(false);
    expect(LocalAuthentication.authenticateAsync).not.toHaveBeenCalled();
  });

  it('stays off, quietly, when the confirmation is cancelled', async () => {
    jest
      .mocked(LocalAuthentication.authenticateAsync)
      .mockResolvedValueOnce({ success: false, error: 'user_cancel' });
    withFlag(true);
    await startApp('/settings/security');
    await fireEvent(await screen.findByRole('switch', { name: BIOMETRIC }), 'valueChange', true);

    await waitFor(() => expect(LocalAuthentication.authenticateAsync).toHaveBeenCalled());
    expect(screen.getByRole('switch', { name: BIOMETRIC })).not.toBeChecked();
    expect(screen.queryByText("Biometric unlock couldn't be changed. Try again.")).toBeNull();
    expect(await loadSession()).not.toHaveProperty('biometricLock');
  });

  it('says so when the device refuses, as Android does to a cancelled write', async () => {
    setBiometrics('cancel');
    withFlag(true);
    await startApp('/settings/security');
    await fireEvent(await screen.findByRole('switch', { name: BIOMETRIC }), 'valueChange', true);

    expect(
      await screen.findByText("Biometric unlock couldn't be changed. Try again."),
    ).toBeOnTheScreen();
    expect(await loadSession()).not.toHaveProperty('biometricLock');
  });
});

describe('where biometric unlock is offered', () => {
  it('not where the organization turned it off', async () => {
    withFlag(false);
    await startApp('/settings/security');
    expect(await screen.findByRole('button', { name: 'Signed-in devices' })).toBeOnTheScreen();
    expect(screen.queryByRole('switch', { name: BIOMETRIC })).not.toBeOnTheScreen();
    expect(LocalAuthentication.getEnrolledLevelAsync).not.toHaveBeenCalled();
    // Nothing to drop: the device isn't touched.
    expect(SecureStore.deleteItemAsync).not.toHaveBeenCalled();
  });

  it('not on a device without strong biometrics', async () => {
    jest
      .mocked(LocalAuthentication.getEnrolledLevelAsync)
      .mockResolvedValueOnce(LocalAuthentication.SecurityLevel.BIOMETRIC_WEAK);
    withFlag(true);
    await startApp('/settings/security');
    await waitFor(() => expect(LocalAuthentication.getEnrolledLevelAsync).toHaveBeenCalled());
    expect(screen.queryByRole('switch', { name: BIOMETRIC })).not.toBeOnTheScreen();
  });

  it('stays offered while on, so it can be turned off on a device that no longer qualifies', async () => {
    jest
      .mocked(LocalAuthentication.getEnrolledLevelAsync)
      .mockResolvedValue(LocalAuthentication.SecurityLevel.BIOMETRIC_WEAK);
    await saveSession(LOCKED_SESSION);
    await saveUnlockItem();
    withFlag(true);
    const router = await startApp('/');
    await waitFor(() => expect(router.getPathname()).toBe('/home'));
    await act(async () => navigation.push('/settings/security'));

    expect(await screen.findByRole('switch', { name: BIOMETRIC })).toBeChecked();
  });

  it('is dropped once unlocked, where the organization has since turned it off', async () => {
    await saveSession(LOCKED_SESSION);
    await saveUnlockItem();
    withFlag(false);
    const router = await startApp('/');
    await waitFor(() => expect(router.getPathname()).toBe('/home'));

    await waitFor(async () => expect(await loadSession()).not.toHaveProperty('biometricLock'));
    expect(await unlockItemSaved()).toBe(false);
  });
});
