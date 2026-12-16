import { envelope, type MockHandler, mockTransport } from '@tests/utils/mockTransport';

import { usePreferencesStore } from '@/stores/preferencesStore';

import { createApiClient } from '../client';
import type { ApiSession } from '../session';

// Jest has no app config; the app reads its version from app.json.
jest.mock('expo-constants', () => ({
  __esModule: true,
  default: { expoConfig: { version: '1.0.0' } },
}));

const BASE = 'https://api.example.test/api/v1';
const expired = { status: 401, data: envelope('token_expired') };

function fakeSession(token: string | null = 'old') {
  const state = { token, refreshToken: 'refresh-1' as string | null, opened: false };
  const session: jest.Mocked<ApiSession> = {
    accessToken: jest.fn(() => state.token),
    awaitsToken: jest.fn(() => state.token === null && state.opened),
    organizationId: jest.fn(() => 'org-1'),
    refreshToken: jest.fn(async () => state.refreshToken),
    saveTokens: jest.fn(async (tokens) => {
      state.token = tokens.access_token;
      state.refreshToken = tokens.refresh_token;
    }),
    end: jest.fn(),
  };
  return { session, state };
}

function tokens(access: string) {
  return { access_token: access, refresh_token: `r-${access}`, expires_in: 900, session_id: 's' };
}

function setUp(handler: MockHandler, token: string | null = 'old') {
  const transport = mockTransport(handler);
  const client = createApiClient({ baseURL: BASE, adapter: transport.adapter });
  const { session, state } = fakeSession(token);
  const onUpgradeRequired = jest.fn();
  client.connect({ session, onUpgradeRequired });
  const refreshes = () => transport.requests.filter((r) => r.url === '/auth/refresh');
  return { client, session, state, onUpgradeRequired, requests: transport.requests, refreshes };
}

// Answers like the API: a request with the old token is expired, the new one is served.
const api: MockHandler = (config) => {
  if (config.url === '/auth/refresh') return { status: 200, data: tokens('new') };
  return config.headers.get('Authorization') === 'Bearer new' ? { status: 200, data: {} } : expired;
};

beforeEach(() => usePreferencesStore.setState({ language: 'en' }));

describe('the API client', () => {
  it('sends the language, the session, and the client headers', async () => {
    usePreferencesStore.setState({ language: 'ar' });
    const { client, requests } = setUp(() => ({ status: 200, data: {} }));
    await client.http.get('/me');
    const headers = requests[0]!.headers;
    expect(headers.get('Accept-Language')).toBe('ar');
    expect(headers.get('Authorization')).toBe('Bearer old');
    expect(headers.get('X-Organization-ID')).toBe('org-1');
    expect(headers.get('X-Client-Version')).toBe('1.0.0');
    expect(headers.get('X-Client-Platform')).toBe('ios');
    expect(headers.get('X-Request-ID')).toEqual(expect.any(String));
  });

  it('keeps an organization the request names itself', async () => {
    const { client, requests } = setUp(() => ({ status: 200, data: {} }));
    await client.http.get('/me/bootstrap', { headers: { 'X-Organization-ID': 'org-2' } });
    expect(requests[0]!.headers.get('X-Organization-ID')).toBe('org-2');
  });

  it('repeats a filter’s name for each of its values', () => {
    const { client } = setUp(() => ({ status: 200, data: {} }));
    const params = { account_type: ['income', 'expense'], status: 'active', q: undefined };
    expect(client.http.getUri({ url: '/accounts', params })).toBe(
      `${BASE}/accounts?account_type=income&account_type=expense&status=active`,
    );
  });

  it('refreshes once for every request that fails together, then retries them', async () => {
    const { client, session, requests, refreshes } = setUp(api);
    const answers = await Promise.all([
      client.http.get('/a'),
      client.http.get('/b'),
      client.http.post('/c', { name: 'Synthetic' }, { headers: { 'Idempotency-Key': 'k-1' } }),
    ]);
    expect(answers.map((answer) => answer.status)).toEqual([200, 200, 200]);
    expect(refreshes()).toHaveLength(1);
    expect(JSON.parse(refreshes()[0]!.data as string)).toEqual({ refresh_token: 'refresh-1' });
    expect(refreshes()[0]!.headers.has('Authorization')).toBe(false);
    expect(session.saveTokens).toHaveBeenCalledTimes(1);
    const retriedPost = requests.filter((r) => r.url === '/c').at(-1)!;
    expect(retriedPost.headers.get('Idempotency-Key')).toBe('k-1');
    expect(JSON.parse(retriedPost.data as string)).toEqual({ name: 'Synthetic' });
  });

  it("uses a token another request's refresh already brought, without refreshing again", async () => {
    const { client, state, refreshes } = setUp((config) => {
      if (config.headers.get('Authorization') === 'Bearer old') {
        state.token = 'new';
        return expired;
      }
      return { status: 200, data: {} };
    });
    await expect(client.http.get('/a')).resolves.toMatchObject({ status: 200 });
    expect(refreshes()).toHaveLength(0);
  });

  it('ends the session when the API rejects the refresh token', async () => {
    const { client, session, refreshes } = setUp((config) =>
      config.url === '/auth/refresh' ? { status: 401, data: envelope('token_invalid') } : expired,
    );
    const failures = await Promise.allSettled([client.http.get('/a'), client.http.get('/b')]);
    expect(failures.map((failure) => failure.status)).toEqual(['rejected', 'rejected']);
    expect(failures[0]).toMatchObject({ reason: { code: 'token_expired' } });
    expect(refreshes()).toHaveLength(1);
    expect(session.end).toHaveBeenCalledWith('refresh_rejected');
  });

  it('keeps the session when the refresh is lost on the network, and tries again later', async () => {
    let online = false;
    const { client, session, refreshes } = setUp((config) => {
      if (config.url === '/auth/refresh') return online ? api(config) : 'network-error';
      return api(config);
    });
    await expect(client.http.get('/a')).rejects.toMatchObject({ kind: 'network' });
    expect(session.end).not.toHaveBeenCalled();
    online = true;
    await expect(client.http.get('/a')).resolves.toMatchObject({ status: 200 });
    expect(refreshes()).toHaveLength(2);
  });

  it('retries a request only once', async () => {
    const { client, refreshes } = setUp((config) =>
      config.url === '/auth/refresh' ? { status: 200, data: tokens('new') } : expired,
    );
    await expect(client.http.get('/a')).rejects.toMatchObject({ code: 'token_expired' });
    expect(refreshes()).toHaveLength(1);
  });

  it.each(['token_invalid', 'account_suspended'] as const)(
    'ends the session on %s',
    async (code) => {
      const { client, session } = setUp(() => ({
        status: code === 'token_invalid' ? 401 : 403,
        data: envelope(code),
      }));
      await expect(client.http.get('/a')).rejects.toMatchObject({ code });
      expect(session.end).toHaveBeenCalledWith(code);
    },
  );

  it('renews a session opened without a network before its first requests, once', async () => {
    const { client, requests, state } = setUp(
      (config) =>
        config.url === '/auth/refresh'
          ? { status: 200, data: tokens('new') }
          : { status: 200, data: {} },
      null,
    );
    state.opened = true;
    await Promise.all([client.http.get('/a'), client.http.get('/b')]);
    expect(requests.map((request) => request.url)).toEqual(['/auth/refresh', '/a', '/b']);
    expect(requests[1]!.headers.get('Authorization')).toBe('Bearer new');
  });

  it('fails like any lost request while that session cannot be renewed', async () => {
    const { client, requests, state, session } = setUp(() => 'network-error', null);
    state.opened = true;
    await expect(client.http.get('/a')).rejects.toMatchObject({ kind: 'network' });
    expect(requests.map((request) => request.url)).toEqual(['/auth/refresh']);
    expect(session.end).not.toHaveBeenCalled();
  });

  it('reports an app version the API refuses', async () => {
    const { client, onUpgradeRequired } = setUp(() => ({
      status: 426,
      data: envelope('client_upgrade_required'),
    }));
    await expect(client.http.get('/a')).rejects.toMatchObject({ status: 426 });
    expect(onUpgradeRequired).toHaveBeenCalledTimes(1);
  });

  it('sends no credentials once disconnected, and has nothing to refresh', async () => {
    const transport = mockTransport(() => expired);
    const client = createApiClient({ baseURL: BASE, adapter: transport.adapter });
    const disconnect = client.connect({ session: fakeSession().session });
    disconnect();
    await expect(client.http.get('/a')).rejects.toMatchObject({ code: 'token_expired' });
    expect(transport.requests[0]!.headers.has('Authorization')).toBe(false);
    expect(transport.requests.filter((r) => r.url === '/auth/refresh')).toHaveLength(0);
  });
});
