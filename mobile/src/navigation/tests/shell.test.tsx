import { ORG_ID, syntheticBootstrap, syntheticTokens } from '@tests/utils/bootstrap';
import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { envelope, type MockHandler } from '@tests/utils/mockTransport';
import { addNetworkStateListener, getNetworkStateAsync } from 'expo-network';
import * as SecureStore from 'expo-secure-store';
import {
  act,
  cleanup,
  fireEvent,
  renderRouter,
  screen,
  waitFor,
} from 'expo-router/testing-library';
import { Alert } from 'react-native';

import { RootStack } from '@/navigation/RootStack';
import { AppProviders } from '@/providers';
import { endSession } from '@/providers/session';
import { loadSession, saveSession } from '@/storage/sessionStorage';
import { useAuthStore } from '@/stores/authStore';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const saved = { refreshToken: 'refresh-old', sessionId: 'session-1', organizationId: ORG_ID };

/** The API of a signed-in user, with `overrides` by path. */
function apiWith(overrides: Record<string, ReturnType<MockHandler>> = {}): MockHandler {
  return (config) =>
    overrides[config.url ?? ''] ??
    {
      '/auth/refresh': { status: 200, data: syntheticTokens('access-2') },
      '/auth/login': { status: 200, data: syntheticTokens('access-1') },
      '/auth/mfa/verify': { status: 200, data: syntheticTokens('access-3') },
      '/auth/logout': { status: 204 },
      '/me/bootstrap': { status: 200, data: syntheticBootstrap() },
    }[config.url ?? ''] ?? { status: 404, data: envelope('not_found') };
}

// The real routes and providers; only the root layout skips the wait for fonts (P1-17's).
function TestRootLayout() {
  return (
    <AppProviders>
      <RootStack />
    </AppProviders>
  );
}

async function start() {
  const routes = { appDir: './app', overrides: { _layout: TestRootLayout } };
  const router = await renderRouter(routes, { initialUrl: '/' });
  await act(async () => {});
  return router;
}

async function signIn(identifier = 'test.user@ems-demo.example', password = 'synthetic-pass') {
  await fireEvent.changeText(screen.getByLabelText('Email or employee code, required'), identifier);
  await fireEvent.changeText(screen.getByLabelText('Password, required'), password);
  await fireEvent.press(screen.getByRole('button', { name: 'Sign in' }));
}

afterEach(async () => {
  // renderRouter turns on fake timers: let the test's last timers run, then hand back real ones.
  await act(async () => {
    jest.runOnlyPendingTimers();
  });
  await cleanup();
  jest.useRealTimers();
});

beforeEach(async () => {
  // Ends the last test's session, so nothing it left running can save it again.
  await endSession('signed_out');
  (SecureStore as unknown as { __reset: () => void }).__reset();
  useAuthStore.setState({ status: 'restoring', lastEnd: null, upgradeRequired: false });
  answerApi(apiWith());
});

describe('the app shell', () => {
  it('opens sign-in when no session is saved', async () => {
    const router = await start();

    await waitFor(() => expect(router.getPathname()).toBe('/login'));
    expect(screen.getByRole('header', { name: 'Sign in' })).toBeOnTheScreen();
  });

  it('restores a saved session into Home, with no Work tab while no module is open', async () => {
    await saveSession(saved);
    const router = await start();

    await waitFor(() => expect(router.getPathname()).toBe('/home'));
    expect(await screen.findByText('Welcome, Test User (synthetic)')).toBeOnTheScreen();
    expect(screen.getByText('Demo Company')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: /More/ })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /Work/ })).toBeNull();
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
    await saveSession(saved);
    await start();

    expect(await screen.findByRole('header', { name: "You're offline" })).toBeOnTheScreen();
    expect(screen.getByRole('alert')).toHaveAccessibleName(/You're offline/);
    expect(apiRequests.some((request) => request.url === '/me/bootstrap')).toBe(false);

    await act(async () => network()({ isConnected: true, isInternetReachable: true }));
    expect(await screen.findByText('Welcome, Test User (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('shows the offline banner over Home when the network drops, and keeps what it shows', async () => {
    await saveSession(saved);
    await start();
    expect(await screen.findByText('Welcome, Test User (synthetic)')).toBeOnTheScreen();

    const network = jest.mocked(addNetworkStateListener).mock.calls.at(-1)![0];
    await act(async () => network({ isConnected: false }));
    expect(screen.getByRole('alert')).toHaveAccessibleName(/You're offline/);
    expect(screen.getByText('Welcome, Test User (synthetic)')).toBeOnTheScreen();

    await act(async () => network({ isConnected: true, isInternetReachable: true }));
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('signs in with a password', async () => {
    const router = await start();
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
    const router = await start();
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
    const router = await start();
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
    await saveSession({ ...saved, organizationId: 'org-gone' });
    answerApi((config) => {
      const gone = config.headers.get('X-Organization-ID') === 'org-gone';
      if (config.url === '/me/bootstrap' && gone) {
        return { status: 403, data: envelope('permission_denied') };
      }
      return apiWith()(config);
    });
    const router = await start();

    await waitFor(() => expect(router.getPathname()).toBe('/home'));
    expect(await screen.findByText('Demo Company')).toBeOnTheScreen();
    await waitFor(() => expect(useAuthStore.getState().organizationId).toBe(ORG_ID));
  });

  it('checks the form before calling the API', async () => {
    const router = await start();
    await waitFor(() => expect(router.getPathname()).toBe('/login'));
    await signIn('', '');

    expect(await screen.findByText('Enter your email or employee code.')).toBeOnTheScreen();
    expect(screen.getByText('Enter your password.')).toBeOnTheScreen();
    expect(apiRequests.some((request) => request.url === '/auth/login')).toBe(false);
  });

  it('shows the API’s message when the password is wrong', async () => {
    const refused = envelope('invalid_credentials', 'The email or password is incorrect.');
    answerApi(apiWith({ '/auth/login': { status: 401, data: refused } }));
    const router = await start();
    await waitFor(() => expect(router.getPathname()).toBe('/login'));
    await signIn();

    expect(await screen.findByText('The email or password is incorrect.')).toBeOnTheScreen();
    expect(router.getPathname()).toBe('/login');
  });

  it('returns to sign-in, saying why, when the API revokes the session', async () => {
    await saveSession(saved);
    answerApi(apiWith({ '/me/bootstrap': { status: 401, data: envelope('token_invalid') } }));
    const router = await start();

    await waitFor(() => expect(router.getPathname()).toBe('/login'));
    expect(
      screen.getByText('You were signed out on this device. Sign in again.'),
    ).toBeOnTheScreen();
  });

  it('lets the user try again when the API is out of reach at start', async () => {
    await saveSession(saved);
    answerApi(() => 'network-error');
    const router = await start();

    expect(await screen.findByText('Try again')).toBeOnTheScreen();
    answerApi(apiWith());
    await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));

    await waitFor(() => expect(router.getPathname()).toBe('/home'));
  });

  it('signs out from More after confirming', async () => {
    const alert = jest.spyOn(Alert, 'alert');
    await saveSession(saved);
    const router = await start();
    await waitFor(() => expect(router.getPathname()).toBe('/home'));
    await fireEvent.press(await screen.findByRole('button', { name: /More/ }));
    await fireEvent.press(await screen.findByRole('button', { name: 'Sign out' }));

    const buttons = alert.mock.calls[0]![2]!;
    await act(async () => buttons.find((button) => button.style === 'destructive')!.onPress!());

    await waitFor(() => expect(router.getPathname()).toBe('/login'));
    expect(apiRequests.some((request) => request.url === '/auth/logout')).toBe(true);
  });

  it('stops at the update screen when the API refuses this version', async () => {
    await saveSession(saved);
    const upgrade = envelope('client_upgrade_required', 'Update the app.');
    answerApi(apiWith({ '/me/bootstrap': { status: 426, data: upgrade } }));
    await start();

    expect(await screen.findByText('Update the app')).toBeOnTheScreen();
  });
});
