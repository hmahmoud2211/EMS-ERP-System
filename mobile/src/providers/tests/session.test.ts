import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { syntheticTokens } from '@tests/utils/bootstrap';
import { deviceFiles } from '@tests/utils/fakeFileSystem';
import { envelope } from '@tests/utils/mockTransport';
import * as SecureStore from 'expo-secure-store';

import { api, apiClient, queryClient } from '@/api';
import { downloadToOpen } from '@/storage/openedFiles';
import { loadSession, saveSession } from '@/storage/sessionStorage';
import { resetAuthState, useAuthStore } from '@/stores/authStore';

import {
  adoptOrganization,
  apiSession,
  endSession,
  restoreSession,
  signOut,
  startSession,
  switchOrganization,
} from '../session';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const saved = { refreshToken: 'refresh-old', sessionId: 'session-1', organizationId: 'org-1' };
let disconnect: () => void;

beforeEach(() => {
  (SecureStore as unknown as { __reset: () => void }).__reset();
  resetAuthState(null);
  useAuthStore.setState({ status: 'restoring', upgradeRequired: false });
  queryClient.clear();
  disconnect = api.connect({ session: apiSession });
});

afterEach(() => disconnect());

describe('starting a session', () => {
  it('keeps the access token in memory and only the refresh token on the device', async () => {
    await startSession(syntheticTokens('access-1'));

    expect(useAuthStore.getState()).toMatchObject({ status: 'signedIn', accessToken: 'access-1' });
    expect(await loadSession()).toEqual({
      refreshToken: 'refresh-access-1',
      sessionId: 'session-1',
      organizationId: null,
    });
  });
});

describe('restoring the session at start', () => {
  it('signs out when nothing is saved, without calling the API', async () => {
    answerApi(() => ({ status: 200, data: syntheticTokens() }));
    await restoreSession();

    expect(useAuthStore.getState()).toMatchObject({ status: 'signedOut', lastEnd: null });
    expect(apiRequests).toHaveLength(0);
  });

  it('renews the saved session and keeps its organization', async () => {
    await saveSession(saved);
    answerApi(() => ({ status: 200, data: syntheticTokens('access-2') }));
    await restoreSession();

    expect(useAuthStore.getState()).toMatchObject({
      status: 'signedIn',
      accessToken: 'access-2',
      organizationId: 'org-1',
    });
    expect(JSON.parse(String(apiRequests[0]!.data))).toEqual({ refresh_token: 'refresh-old' });
    expect(await loadSession()).toMatchObject({
      refreshToken: 'refresh-access-2',
      organizationId: 'org-1',
    });
  });

  it('ends a session the API rejects, and wipes it from the device', async () => {
    await saveSession(saved);
    answerApi(() => ({ status: 401, data: envelope('token_invalid') }));
    await restoreSession();

    expect(useAuthStore.getState()).toMatchObject({ status: 'signedOut', lastEnd: 'expired' });
    await expect(loadSession()).resolves.toBeNull();
  });

  it('keeps the session when the API is out of reach, so the user can try again', async () => {
    await saveSession(saved);
    answerApi(() => 'network-error');
    await restoreSession();

    expect(useAuthStore.getState().status).toBe('unreachable');
    expect(await loadSession()).toEqual(saved);
  });
});

describe('ending the session', () => {
  it('signs out on the API, then forgets the session and every cached answer', async () => {
    await startSession(syntheticTokens());
    queryClient.setQueryData(['bootstrap', null], { cached: true });
    answerApi(() => ({ status: 204 }));
    await signOut();

    expect(apiRequests.map((request) => request.url)).toEqual(['/auth/logout']);
    expect(useAuthStore.getState()).toMatchObject({ status: 'signedOut', lastEnd: 'signed_out' });
    expect(queryClient.getQueryData(['bootstrap', null])).toBeUndefined();
    await expect(loadSession()).resolves.toBeNull();
  });

  it('wipes the file opened last from the device', async () => {
    await startSession(syntheticTokens());
    await downloadToOpen('https://storage.example.test/plan', 'plan.pdf');
    expect(deviceFiles.size).toBe(1);
    await endSession('signed_out');
    expect(deviceFiles.size).toBe(0);
  });

  it('still signs out on this device when the API cannot be reached', async () => {
    await startSession(syntheticTokens());
    answerApi(() => 'network-error');
    await signOut();

    expect(useAuthStore.getState().status).toBe('signedOut');
    await expect(loadSession()).resolves.toBeNull();
  });

  it.each([
    ['token_invalid', 'revoked'],
    ['account_suspended', 'suspended'],
  ] as const)('ends the session on %s and says why', async (code, end) => {
    await startSession(syntheticTokens());
    answerApi(() => ({ status: 401, data: envelope(code) }));
    await expect(apiClient.get('/me')).rejects.toMatchObject({ code });

    expect(useAuthStore.getState()).toMatchObject({ status: 'signedOut', lastEnd: end });
  });

  it('wipes the state even when the device store fails', async () => {
    await startSession(syntheticTokens());
    jest.mocked(SecureStore.deleteItemAsync).mockRejectedValueOnce(new Error('keychain'));
    await endSession('signed_out');

    expect(useAuthStore.getState()).toMatchObject({ status: 'signedOut', accessToken: null });
  });
});

describe('a session that ends while a write is in flight', () => {
  it('is not saved back on the device', async () => {
    await startSession(syntheticTokens());
    const adopting = adoptOrganization('org-9');
    await endSession('signed_out');
    await adopting;

    await expect(loadSession()).resolves.toBeNull();
  });

  it('drops tokens from a refresh that finished after sign-out', async () => {
    await startSession(syntheticTokens());
    const saving = apiSession.saveTokens(syntheticTokens('late'));
    await endSession('signed_out');
    await saving;

    await expect(loadSession()).resolves.toBeNull();
    expect(useAuthStore.getState().accessToken).toBeNull();
  });
});

describe('switching organization', () => {
  it('sends the new one, saves it for the next start, and drops the old answers', async () => {
    await startSession(syntheticTokens());
    queryClient.setQueryData(['projects'], ['from the old organization']);
    await switchOrganization('org-2');

    expect(useAuthStore.getState().organizationId).toBe('org-2');
    expect(await loadSession()).toMatchObject({ organizationId: 'org-2' });
    expect(queryClient.getQueryData(['projects'])).toBeUndefined();

    answerApi(() => ({ status: 200, data: {} }));
    await apiClient.get('/me');
    expect(apiRequests[0]!.headers.get('X-Organization-ID')).toBe('org-2');
  });
});
