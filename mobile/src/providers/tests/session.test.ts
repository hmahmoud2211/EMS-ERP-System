import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { syntheticBootstrap, syntheticTokens } from '@tests/utils/bootstrap';
import { deviceFiles } from '@tests/utils/fakeFileSystem';
import { offlineFileExists, resetOfflineFiles, storedRows } from '@tests/utils/fakeSqlite';
import { envelope } from '@tests/utils/mockTransport';
import { syntheticChange } from '@tests/utils/offline';
import * as SecureStore from 'expo-secure-store';

import { api, apiClient, queryClient } from '@/api';
import { endOffline, KEPT_OFFLINE, resumeOffline, sendOrKeep, unsentCount } from '@/offline';
import { keepQueries } from '@/offline/queryKeeper';
import { downloadToOpen } from '@/storage/openedFiles';
import { loadSession, saveSession } from '@/storage/sessionStorage';
import { resetAuthState, useAuthStore } from '@/stores/authStore';

import {
  adoptOrganization,
  apiSession,
  endSession,
  restoreSession,
  signOut,
  START_WAIT_MS,
  startSession,
  switchOrganization,
} from '../session';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const saved = { refreshToken: 'refresh-old', sessionId: 'session-1', organizationId: 'org-1' };
let disconnect: () => void;

beforeEach(async () => {
  await endOffline();
  resetOfflineFiles();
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

describe('restoring the session without a network', () => {
  const bootstrap = syntheticBootstrap({ active_organization_id: 'org-1' });
  let stop: () => void;

  /** A device that was used before, with the bootstrap it kept; then the app was closed. */
  beforeEach(async () => {
    await saveSession(saved);
    useAuthStore.setState({ organizationId: 'org-1' });
    await resumeOffline('org-1');
    stop = keepQueries();
    const queryKey = ['bootstrap', 'org-1'];
    await queryClient.fetchQuery({ queryKey, queryFn: () => bootstrap, ...KEPT_OFFLINE });
    await new Promise((resolve) => setTimeout(resolve, 5));
    queryClient.clear();
  });
  afterEach(() => stop());

  it('opens the app with what it kept', async () => {
    answerApi(() => 'network-error');
    await restoreSession();

    expect(useAuthStore.getState()).toMatchObject({
      status: 'signedIn',
      accessToken: null,
      organizationId: 'org-1',
    });
    expect(queryClient.getQueryData(['bootstrap', 'org-1'])).toEqual(bootstrap);
    expect(await loadSession()).toEqual(saved);
  });

  it('renews the session with the first request that gets through', async () => {
    answerApi(() => 'network-error');
    await restoreSession();
    answerApi((config) =>
      config.url === '/auth/refresh'
        ? { status: 200, data: syntheticTokens('access-2') }
        : { status: 200, data: {} },
    );
    await apiClient.get('/me');

    expect(apiRequests.map((request) => request.url)).toEqual(['/auth/refresh', '/me']);
    expect(useAuthStore.getState().accessToken).toBe('access-2');
  });

  it('does not wait longer than a moment for a slow API, and takes its answer later', async () => {
    jest.useFakeTimers();
    try {
      let answer: () => void = () => undefined;
      answerApi(
        () =>
          new Promise((resolve) => {
            answer = () => resolve({ status: 200, data: syntheticTokens('late') });
          }),
      );
      const restoring = restoreSession();
      await jest.advanceTimersByTimeAsync(START_WAIT_MS - 1);
      expect(useAuthStore.getState().status).toBe('restoring');
      await jest.advanceTimersByTimeAsync(1);
      await restoring;
      expect(useAuthStore.getState()).toMatchObject({ status: 'signedIn', accessToken: null });

      answer();
      await jest.advanceTimersByTimeAsync(0);
      expect(useAuthStore.getState().accessToken).toBe('late');
    } finally {
      jest.useRealTimers();
    }
  });

  it('still ends a session the API rejects, and wipes what it kept', async () => {
    answerApi(() => ({ status: 401, data: envelope('token_invalid') }));
    await restoreSession();
    await new Promise((resolve) => setTimeout(resolve, 5));

    expect(useAuthStore.getState()).toMatchObject({ status: 'signedOut', lastEnd: 'expired' });
    expect(queryClient.getQueryData(['bootstrap', 'org-1'])).toBeUndefined();
    expect(offlineFileExists()).toBe(false);
  });

  it('stays out of reach for an organization it kept nothing of', async () => {
    await saveSession({ ...saved, organizationId: 'org-2' });
    answerApi(() => 'network-error');
    await restoreSession();
    expect(useAuthStore.getState().status).toBe('unreachable');
  });
});

describe('what the session kept on the device', () => {
  async function withUnsentChange(): Promise<void> {
    answerApi(() => 'network-error');
    await startSession(syntheticTokens());
    await adoptOrganization('org-1');
    await sendOrKeep(syntheticChange());
    expect(unsentCount()).toBe(1);
  }

  it('is wiped at sign-out, changes included', async () => {
    await withUnsentChange();
    await signOut();
    expect(offlineFileExists()).toBe(false);
    expect(unsentCount()).toBe(0);
    await expect(SecureStore.getItemAsync('ems.offline-key')).resolves.toBeNull();
  });

  it('is counted when it is lost, for the sign-in screen to say', async () => {
    await withUnsentChange();
    await endSession('expired');
    expect(useAuthStore.getState()).toMatchObject({ lastEnd: 'expired', unsentLost: 1 });
    await startSession(syntheticTokens());
    expect(useAuthStore.getState().unsentLost).toBe(0);
  });

  it('never reaches the next session, even if an earlier wipe was cut short', async () => {
    await withUnsentChange();
    // The app is killed before the wipe: the next start finds no session, only the file.
    await startSession(syntheticTokens('other'));
    await resumeOffline('org-1');
    expect(unsentCount()).toBe(0);
  });

  it('is wiped when the app starts without a session', async () => {
    await withUnsentChange();
    await SecureStore.deleteItemAsync('ems.session');
    await restoreSession();
    expect(offlineFileExists()).toBe(false);
  });

  it('does not keep anybody from signing in when the device cannot store it', async () => {
    const warn = jest.spyOn(console, 'warn').mockImplementation(() => undefined);
    // The unlock item goes first, then the key of the offline store.
    jest
      .mocked(SecureStore.deleteItemAsync)
      .mockResolvedValueOnce(undefined)
      .mockRejectedValueOnce(new Error('keychain'));
    await startSession(syntheticTokens());
    expect(useAuthStore.getState().status).toBe('signedIn');
    expect(warn).toHaveBeenCalledWith('offline.unavailable', {});
    await adoptOrganization('org-1');
    answerApi(() => 'network-error');
    await expect(sendOrKeep(syntheticChange())).rejects.toMatchObject({ kind: 'network' });
    warn.mockRestore();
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

  it('drops an answer that is still on its way for the old one', async () => {
    await startSession(syntheticTokens());
    await adoptOrganization('org-1');
    const stop = keepQueries();
    let answer: (value: string) => void = () => undefined;
    const queryFn = () => new Promise<string>((resolve) => (answer = resolve));
    const asking = queryClient.fetchQuery({ queryKey: ['visits'], queryFn, ...KEPT_OFFLINE });
    // It arrives while the new organization is being saved.
    jest.mocked(SecureStore.setItemAsync).mockImplementationOnce(async () => {
      answer('from the old organization');
      await new Promise((resolve) => setTimeout(resolve, 5));
    });
    await Promise.all([asking.catch(() => undefined), switchOrganization('org-2')]);
    stop();

    expect(storedRows('cached_queries')).toEqual([]);
    expect(queryClient.getQueryData(['visits'])).toBeUndefined();
  });
});
