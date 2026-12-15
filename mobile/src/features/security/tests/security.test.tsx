import { apiWith, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor, within } from 'expo-router/testing-library';
import { Alert, type AlertButton } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const sent = (method: string, url: string) =>
  apiRequests.filter((request) => request.method === method && request.url === url);

/** Answers the next confirmation dialogs with the button at `index` (0 cancel, 1 confirm). */
function answerDialogsWith(index: number) {
  return jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
    (buttons as AlertButton[] | undefined)?.[index]?.onPress?.();
  });
}

describe('security', () => {
  it('opens from More with the password and two-step verification', async () => {
    const user = syntheticUser({ password_changed_at: '2026-03-01T12:00:00Z', mfa_enabled: true });
    answerApi(apiWith({ '/me/bootstrap': { status: 200, data: syntheticBootstrap({ user }) } }));
    const router = await startApp('/more');
    await fireEvent.press(await screen.findByRole('button', { name: 'Security' }));

    await waitFor(() => expect(router.getPathname()).toBe('/settings/security'));
    expect(
      await screen.findByRole('button', { name: 'Password, Changed 1 Mar 2026' }),
    ).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Two-step verification, On' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Signed-in devices' })).toBeOnTheScreen();
  });

  it('changes the password and goes back', async () => {
    answerApi(apiWith({ '/me/password': { status: 204 } }));
    const router = await startApp('/settings/security');
    await fireEvent.press(await screen.findByRole('button', { name: /^Password/ }));
    await waitFor(() => expect(router.getPathname()).toBe('/settings/security/password'));

    await fireEvent.changeText(
      screen.getByLabelText('Current password, required'),
      'synthetic-old-pass',
    );
    await fireEvent.changeText(
      screen.getByLabelText('New password, required'),
      'synthetic-new-pass-1',
    );
    await fireEvent.changeText(
      screen.getByLabelText('Repeat the new password, required'),
      'synthetic-new-pass-1',
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Change password' }));

    await waitFor(() => expect(router.getPathname()).toBe('/settings/security'));
    expect(await screen.findByText('Your password was changed.')).toBeOnTheScreen();
    expect(JSON.parse(String(sent('post', '/me/password')[0]?.data))).toEqual({
      current_password: 'synthetic-old-pass',
      new_password: 'synthetic-new-pass-1',
    });
  });
});

describe('signed-in devices', () => {
  const session = (id: string, overrides: object = {}) => ({
    id,
    device_name: null,
    platform: 'ios',
    app_version: '1.0.0',
    ip_network: '192.0.2.0/24',
    created_at: '2026-02-01T00:00:00Z',
    last_seen_at: '2026-03-01T12:00:00Z',
    expires_at: '2026-04-01T00:00:00Z',
    current: false,
    ...overrides,
  });
  const SESSIONS = [
    session('session-2', { device_name: 'Pixel (synthetic)', platform: 'android' }),
    session('session-1', { device_name: 'iPhone (synthetic)', current: true }),
    session('session-3', { platform: null }),
  ];

  /** The sessions, and what ending them answers; ending the others needs a recent sign-in. */
  function sessionsApi(endOne: MockAnswer = { status: 204 }): MockHandler {
    const api = apiWith({ '/me/sessions': { status: 200, data: { items: SESSIONS } } });
    let confirmed = false;
    return (config) => {
      if (config.url === '/auth/reauthenticate') {
        confirmed = true;
        return { status: 200, data: { valid_for: 300 } };
      }
      if (config.url === '/me/sessions/actions/end-others') {
        return confirmed
          ? { status: 204 }
          : { status: 403, data: envelope('reauthentication_required') };
      }
      if (config.url?.startsWith('/me/sessions/session-')) return endOne;
      return api(config);
    };
  }

  it('lists this device first, then the others by name or platform', async () => {
    answerApi(sessionsApi());
    await startApp('/settings/security/sessions');

    const rows = await screen.findAllByRole('button', { name: /Last active/ });
    expect(rows.map((row) => row.props.accessibilityLabel)).toEqual([
      'Pixel (synthetic), Last active 1 Mar 2026, 07:00',
      'Unknown device, Last active 1 Mar 2026, 07:00',
    ]);
    expect(screen.getByText('iPhone (synthetic)')).toBeOnTheScreen();
    expect(screen.getAllByText(/^This device$|^Last active/)[0]).toHaveTextContent('This device');
    expect(screen.queryByRole('button', { name: /This device/ })).not.toBeOnTheScreen();
  });

  it('signs one device out once confirmed', async () => {
    answerApi(sessionsApi());
    answerDialogsWith(1);
    await startApp('/settings/security/sessions');
    await fireEvent.press(await screen.findByRole('button', { name: /^Pixel/ }));

    expect(await screen.findByText('Pixel (synthetic) was signed out.')).toBeOnTheScreen();
    expect(sent('delete', '/me/sessions/session-2')).toHaveLength(1);
    expect(Alert.alert).toHaveBeenCalledWith(
      'Sign this device out?',
      'Pixel (synthetic) will need to sign in again.',
      expect.any(Array),
      expect.anything(),
    );
    await waitFor(() => expect(sent('get', '/me/sessions')).toHaveLength(2));
  });

  it('sends nothing when the dialog is cancelled, and shows a failure', async () => {
    const gone = envelope('not_found', 'This session has already ended.');
    answerApi(sessionsApi({ status: 404, data: gone }));
    const dialog = answerDialogsWith(0);
    await startApp('/settings/security/sessions');
    await fireEvent.press(await screen.findByRole('button', { name: /^Pixel/ }));
    expect(sent('delete', '/me/sessions/session-2')).toHaveLength(0);

    dialog.mockRestore();
    answerDialogsWith(1);
    await fireEvent.press(screen.getByRole('button', { name: /^Pixel/ }));
    expect(await screen.findByText('This session has already ended.')).toBeOnTheScreen();
  });

  it('signs every other device out after confirming the password', async () => {
    answerApi(sessionsApi());
    answerDialogsWith(1);
    await startApp('/settings/security/sessions');
    await fireEvent.press(
      await screen.findByRole('button', { name: 'Sign out all other devices' }),
    );

    const sheet = await screen.findByRole('header', { name: "Confirm it's you" });
    expect(sheet).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Password'), 'amber-harbor-lantern');
    await fireEvent.press(screen.getByRole('button', { name: 'Confirm' }));

    expect(await screen.findByText('All other devices were signed out.')).toBeOnTheScreen();
    expect(sent('post', '/me/sessions/actions/end-others')).toHaveLength(2);
  });

  it('says nothing when the user closes the password sheet', async () => {
    answerApi(sessionsApi());
    answerDialogsWith(1);
    await startApp('/settings/security/sessions');
    await fireEvent.press(
      await screen.findByRole('button', { name: 'Sign out all other devices' }),
    );
    await fireEvent.press(await screen.findByRole('button', { name: 'Close' }));

    await waitFor(() =>
      expect(screen.queryByRole('header', { name: "Confirm it's you" })).not.toBeOnTheScreen(),
    );
    expect(screen.queryByRole('alert')).not.toBeOnTheScreen();
    expect(sent('post', '/me/sessions/actions/end-others')).toHaveLength(1);
  });

  it('offers nothing to sign out when only this device is signed in', async () => {
    const only = { items: [session('session-1', { current: true })] };
    answerApi(apiWith({ '/me/sessions': { status: 200, data: only } }));
    await startApp('/settings/security/sessions');

    expect(await screen.findByText('This device')).toBeOnTheScreen();
    expect(
      screen.queryByRole('button', { name: 'Sign out all other devices' }),
    ).not.toBeOnTheScreen();
    expect(within(screen.getByText('This device').parent!).queryByRole('button')).toBeNull();
  });
});
