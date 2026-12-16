import { act, cleanup, renderRouter } from 'expo-router/testing-library';
import * as SecureStore from 'expo-secure-store';

import { RootStack } from '@/navigation/RootStack';
import { AppProviders } from '@/providers';
import { endSession } from '@/providers/session';
import { useAuthStore } from '@/stores/authStore';
import { usePreferencesStore } from '@/stores/preferencesStore';

import { ORG_ID, syntheticBootstrap, syntheticTokens } from './bootstrap';
import { resetDeviceFiles } from './fakeFileSystem';
import { resetOfflineFiles } from './fakeSqlite';
import { FakeWebSocket } from './fakeWebSocket';
import { answerApi } from './mockApi';
import { envelope, type MockAnswer, type MockHandler } from './mockTransport';

// These tests render the real `app/` routes against the mocked API. Each test file also needs
// `jest.mock('@/api/client', () => jest.requireActual('@tests/utils/mockApi').mockApiModule())`.

/** The session a previous run saved on the device. */
export const SAVED_SESSION = {
  refreshToken: 'refresh-old',
  sessionId: 'session-1',
  organizationId: ORG_ID,
};

/** The API of a signed-in user, with `overrides` by path. */
export function apiWith(overrides: Record<string, MockAnswer> = {}): MockHandler {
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

/**
 * The API of a signed-in user with `routes` by method and path, such as `'post /users'`, each an
 * answer or a handler; anything else as `apiWith(overrides)`.
 */
export function apiRoutes(
  routes: Record<string, MockAnswer | MockHandler>,
  overrides: Record<string, MockAnswer> = {},
): MockHandler {
  const fallback = apiWith(overrides);
  return (config) => {
    const route = routes[`${config.method ?? 'get'} ${config.url ?? ''}`];
    if (route === undefined) return fallback(config);
    return typeof route === 'function' ? route(config) : route;
  };
}

// The real providers and navigator; only the root layout skips the wait for fonts (P1-17's).
function TestRootLayout() {
  return (
    <AppProviders>
      <RootStack />
    </AppProviders>
  );
}

/**
 * Renders the app at `initialUrl`, as a cold start or a link would open it. `renderRouter` never
 * runs effects twice, even under `StrictMode`: test that with `render` (`verifyOnce.test.tsx`).
 */
export async function startApp(initialUrl = '/') {
  const routes = { appDir: './app', overrides: { _layout: TestRootLayout } };
  const router = await renderRouter(routes, { initialUrl });
  await act(async () => {});
  return router;
}

/** Before each test: no session in memory or on the device, and a signed-in user's API. */
export async function resetApp(): Promise<void> {
  // Ends the last test's session, so nothing it left running can save it again.
  await endSession('signed_out');
  (SecureStore as unknown as { __reset: () => void }).__reset();
  const fresh = { lastEnd: null, unsentLost: 0, upgradeRequired: false };
  useAuthStore.setState({ status: 'restoring', ...fresh });
  // The device's choices, as on a fresh install.
  usePreferencesStore.setState({ themePreference: 'system', language: null, digits: 'latn' });
  FakeWebSocket.opened.length = 0;
  resetDeviceFiles();
  resetOfflineFiles();
  answerApi(apiWith());
}

/** After each test: renderRouter turns on fake timers, so let the last ones run, then unmount. */
export async function settleApp(): Promise<void> {
  await act(async () => {
    jest.runOnlyPendingTimers();
  });
  await cleanup();
  jest.useRealTimers();
}
