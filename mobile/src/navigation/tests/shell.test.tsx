import { apiWith, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { ORG_ID, syntheticBootstrap } from '@tests/utils/bootstrap';
import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { addNetworkStateListener, getNetworkStateAsync } from 'expo-network';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert } from 'react-native';

import { loadSession, saveSession } from '@/storage/sessionStorage';
import { useAuthStore } from '@/stores/authStore';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

async function signIn(identifier = 'test.user@ems-demo.example', password = 'synthetic-pass') {
  await fireEvent.changeText(screen.getByLabelText('Email or employee code, required'), identifier);
  await fireEvent.changeText(screen.getByLabelText('Password, required'), password);
  await fireEvent.press(screen.getByRole('button', { name: 'Sign in' }));
}

afterEach(settleApp);
beforeEach(resetApp);

describe('the app shell', () => {
  it('opens sign-in when no session is saved', async () => {
    const router = await startApp();

    await waitFor(() => expect(router.getPathname()).toBe('/login'));
    expect(screen.getByRole('header', { name: 'Sign in' })).toBeOnTheScreen();
  });

  it('restores a saved session into Home, with no Modules tab while no module is open', async () => {
    await saveSession(SAVED_SESSION);
    const router = await startApp();

    await waitFor(() => expect(router.getPathname()).toBe('/home'));
    expect(await screen.findByRole('header', { name: 'Test User (synthetic)' })).toBeOnTheScreen();
    expect(screen.getByText('Demo Company')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Profile' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Modules' })).toBeNull();
    // Nothing to start either, so there is no button for it.
    expect(screen.queryByRole('button', { name: 'Quick actions' })).toBeNull();
    const bootstrap = apiRequests.find((request) => request.url === '/me/bootstrap');
    expect(bootstrap?.headers.get('X-Organization-ID')).toBe(ORG_ID);
  });

  it('says it is offline when the network drops before the bootstrap, and loads on return', async () => {
    // The network drops just as the refresh answers, before the bootstrap is asked for.
    const network = () => jest.mocked(addNetworkStateListener).mock.calls.at(-1)![0];
    jest.mocked(getNetworkStateAsync).mockReturnValueOnce(new Promise(() => undefined));
    const online = apiWith();
    answerApi((config) => {
      if (config.url === '/auth/refresh') network()({ isConnected: false });
      return online(config);
    });
    await saveSession(SAVED_SESSION);
    await startApp();

    expect(await screen.findByRole('header', { name: "You're offline" })).toBeOnTheScreen();
    expect(screen.getByRole('alert')).toHaveAccessibleName(/You're offline/);
    expect(apiRequests.some((request) => request.url === '/me/bootstrap')).toBe(false);

    await act(async () => network()({ isConnected: true, isInternetReachable: true }));
    expect(await screen.findByRole('header', { name: 'Test User (synthetic)' })).toBeOnTheScreen();
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('shows the offline banner over Home when the network drops, and keeps what it shows', async () => {
    await saveSession(SAVED_SESSION);
    await startApp();
    expect(await screen.findByRole('header', { name: 'Test User (synthetic)' })).toBeOnTheScreen();

    const network = jest.mocked(addNetworkStateListener).mock.calls.at(-1)![0];
    await act(async () => network({ isConnected: false }));
    expect(screen.getByRole('alert')).toHaveAccessibleName(/You're offline/);
    expect(screen.getByRole('header', { name: 'Test User (synthetic)' })).toBeOnTheScreen();

    await act(async () => network({ isConnected: true, isInternetReachable: true }));
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('tells the user on Home when their role needs two-step verification', async () => {
    answerApi(
      apiWith({
        '/me/bootstrap': {
          status: 200,
          data: syntheticBootstrap({ mfa_enrollment_required: true }),
        },
      }),
    );
    await saveSession(SAVED_SESSION);
    await startApp();

    expect(
      await screen.findByRole('header', { name: 'Set up two-step verification' }),
    ).toBeOnTheScreen();
  });

  it('signs in with a password', async () => {
    const router = await startApp();
    await waitFor(() => expect(router.getPathname()).toBe('/login'));
    await signIn();

    await waitFor(() => expect(router.getPathname()).toBe('/home'));
    // The organization the API chose is kept for the next requests and starts.
    await waitFor(() => expect(useAuthStore.getState().organizationId).toBe(ORG_ID));
    expect(await loadSession()).toMatchObject({ organizationId: ORG_ID });
    const login = apiRequests.find((request) => request.url === '/auth/login');
    expect(JSON.parse(String(login?.data))).toEqual({
      identifier: 'test.user@ems-demo.example',
      password: 'synthetic-pass',
    });
  });

  it('asks for the second step when the account has MFA', async () => {
    const challenge = { mfa_required: true, challenge_token: 'challenge-1', expires_in: 300 };
    answerApi(apiWith({ '/auth/login': { status: 200, data: challenge } }));
    const router = await startApp();
    await waitFor(() => expect(router.getPathname()).toBe('/login'));
    await signIn();

    await waitFor(() => expect(router.getPathname()).toBe('/mfa'));
    await fireEvent.changeText(screen.getByLabelText('Code, required'), '123456');
    await fireEvent.press(screen.getByRole('button', { name: 'Verify' }));

    await waitFor(() => expect(router.getPathname()).toBe('/home'));
    const verify = apiRequests.find((request) => request.url === '/auth/mfa/verify');
    expect(JSON.parse(String(verify?.data))).toEqual({
      challenge_token: 'challenge-1',
      code: '123456',
    });
  });

  it('offers only a new sign-in once the challenge is no longer valid', async () => {
    const challenge = { mfa_required: true, challenge_token: 'challenge-1', expires_in: 300 };
    const invalid = envelope('auth.mfa_challenge_invalid', 'Sign in again.');
    answerApi(
      apiWith({
        '/auth/login': { status: 200, data: challenge },
        '/auth/mfa/verify': { status: 401, data: invalid },
      }),
    );
    const router = await startApp();
    await waitFor(() => expect(router.getPathname()).toBe('/login'));
    await signIn();
    await waitFor(() => expect(router.getPathname()).toBe('/mfa'));
    await fireEvent.changeText(screen.getByLabelText('Code, required'), '123456');
    await fireEvent.press(screen.getByRole('button', { name: 'Verify' }));

    expect(await screen.findByText('Sign in again.')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Verify' })).toBeNull();
    await fireEvent.press(screen.getByRole('button', { name: 'Back to sign in' }));
    await waitFor(() => expect(router.getPathname()).toBe('/login'));
    expect(useAuthStore.getState().mfaChallenge).toBeNull();
  });

  it('falls back to the API’s organization when the saved one is out of reach', async () => {
    await saveSession({ ...SAVED_SESSION, organizationId: 'org-gone' });
    answerApi((config) => {
      const gone = config.headers.get('X-Organization-ID') === 'org-gone';
      if (config.url === '/me/bootstrap' && gone) {
        return { status: 403, data: envelope('permission_denied') };
      }
      return apiWith()(config);
    });
    const router = await startApp();

    await waitFor(() => expect(router.getPathname()).toBe('/home'));
    expect(await screen.findByText('Demo Company')).toBeOnTheScreen();
    await waitFor(() => expect(useAuthStore.getState().organizationId).toBe(ORG_ID));
  });

  it('checks the form before calling the API', async () => {
    const router = await startApp();
    await waitFor(() => expect(router.getPathname()).toBe('/login'));
    await signIn('', '');

    expect(await screen.findByText('Enter your email or employee code.')).toBeOnTheScreen();
    expect(screen.getByText('Enter your password.')).toBeOnTheScreen();
    expect(apiRequests.some((request) => request.url === '/auth/login')).toBe(false);
  });

  it('shows the API’s message when the password is wrong', async () => {
    const refused = envelope('invalid_credentials', 'The email or password is incorrect.');
    answerApi(apiWith({ '/auth/login': { status: 401, data: refused } }));
    const router = await startApp();
    await waitFor(() => expect(router.getPathname()).toBe('/login'));
    await signIn();

    expect(await screen.findByText('The email or password is incorrect.')).toBeOnTheScreen();
    expect(router.getPathname()).toBe('/login');
  });

  it('returns to sign-in, saying why, when the API revokes the session', async () => {
    await saveSession(SAVED_SESSION);
    answerApi(apiWith({ '/me/bootstrap': { status: 401, data: envelope('token_invalid') } }));
    const router = await startApp();

    await waitFor(() => expect(router.getPathname()).toBe('/login'));
    expect(
      screen.getByText('You were signed out on this device. Sign in again.'),
    ).toBeOnTheScreen();
  });

  it('lets the user try again when the API is out of reach at start', async () => {
    await saveSession(SAVED_SESSION);
    answerApi(() => 'network-error');
    const router = await startApp();

    expect(await screen.findByText('Try again')).toBeOnTheScreen();
    answerApi(apiWith());
    await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));

    await waitFor(() => expect(router.getPathname()).toBe('/home'));
  });

  it('signs out from Profile after confirming', async () => {
    const alert = jest.spyOn(Alert, 'alert');
    await saveSession(SAVED_SESSION);
    const router = await startApp();
    await waitFor(() => expect(router.getPathname()).toBe('/home'));
    await fireEvent.press(await screen.findByRole('button', { name: 'Profile' }));
    await fireEvent.press(await screen.findByRole('button', { name: 'Sign out' }));

    const buttons = alert.mock.calls[0]![2]!;
    await act(async () => buttons.find((button) => button.style === 'destructive')!.onPress!());

    await waitFor(() => expect(router.getPathname()).toBe('/login'));
    expect(apiRequests.some((request) => request.url === '/auth/logout')).toBe(true);
  });

  it('stops at the update screen when the API refuses this version', async () => {
    await saveSession(SAVED_SESSION);
    const upgrade = envelope('client_upgrade_required', 'Update the app.');
    answerApi(apiWith({ '/me/bootstrap': { status: 426, data: upgrade } }));
    await startApp();

    expect(await screen.findByText('Update the app')).toBeOnTheScreen();
  });
});
