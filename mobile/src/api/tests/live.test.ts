import { FakeWebSocket } from '@tests/utils/fakeWebSocket';

import { createLiveConnection, type LiveConnectionOptions } from '../live';

const latest = () => FakeWebSocket.opened.at(-1)!;

function connection(overrides: Partial<LiveConnectionOptions> = {}) {
  const options = {
    url: 'wss://api.example.test/api/v1/ws',
    accessToken: jest.fn(() => 'access-1'),
    refresh: jest.fn(() => Promise.resolve<string | null>('access-2')),
    onMessage: jest.fn(),
    onReconnect: jest.fn(),
    ...overrides,
  };
  return { ...options, live: createLiveConnection(options) };
}

beforeEach(() => {
  jest.useFakeTimers();
  FakeWebSocket.opened.length = 0;
});
afterEach(() => jest.useRealTimers());

describe('the live connection', () => {
  it('authenticates with its first message, never in the URL, then passes messages on', () => {
    const { live, onMessage } = connection();
    live.start();
    live.start();
    expect(FakeWebSocket.opened).toHaveLength(1);
    expect(latest().url).toBe('wss://api.example.test/api/v1/ws');
    latest().open();
    expect(latest().sent).toEqual([{ type: 'auth', data: { access_token: 'access-1' } }]);
    latest().say('auth.ok');
    latest().say('notification.created', { organization_id: 'o-1' });
    expect(jest.mocked(onMessage).mock.calls).toEqual([
      [{ type: 'notification.created', data: { organization_id: 'o-1' } }],
    ]);
    latest().onmessage?.({ data: 'not json' });
    latest().onmessage?.({ data: '{"type": 5}' });
    expect(onMessage).toHaveBeenCalledTimes(1);
    live.stop();
  });

  it('pings only once it is accepted, and stops when it ends', () => {
    const { live } = connection();
    live.start();
    latest().open();
    jest.advanceTimersByTime(60_000);
    expect(latest().sent).toHaveLength(1);
    latest().say('auth.ok');
    jest.advanceTimersByTime(60_000);
    expect(latest().sent.slice(1)).toEqual([{ type: 'ping' }, { type: 'ping' }]);
    live.stop();
    expect(latest().closed).toBe(true);
    jest.advanceTimersByTime(120_000);
    expect(latest().sent).toHaveLength(3);
    expect(FakeWebSocket.opened).toHaveLength(1);
  });

  it('comes back after a loss, waiting longer each time, and asks for a refetch', () => {
    const { live, onReconnect } = connection();
    live.start();
    latest().open();
    latest().say('auth.ok');
    expect(onReconnect).not.toHaveBeenCalled();
    latest().end(1011);
    jest.advanceTimersByTime(1_000);
    expect(FakeWebSocket.opened).toHaveLength(2);
    latest().end(1006);
    jest.advanceTimersByTime(999);
    expect(FakeWebSocket.opened).toHaveLength(2);
    jest.advanceTimersByTime(1_001);
    expect(FakeWebSocket.opened).toHaveLength(3);
    latest().open();
    latest().say('auth.ok');
    expect(onReconnect).toHaveBeenCalledTimes(1);
    live.stop();
  });

  it('renews an expired token before it comes back', async () => {
    const { live, refresh } = connection();
    live.start();
    latest().end(4401);
    await jest.advanceTimersByTimeAsync(1_000);
    expect(refresh).toHaveBeenCalledTimes(1);
    expect(FakeWebSocket.opened).toHaveLength(2);
    live.stop();
  });

  it('stays away once the session is gone, or the server refuses it', async () => {
    const gone = connection({ refresh: jest.fn(() => Promise.resolve(null)) });
    gone.live.start();
    latest().end(4401);
    await jest.advanceTimersByTimeAsync(120_000);
    expect(FakeWebSocket.opened).toHaveLength(1);

    const refused = connection();
    refused.live.start();
    latest().end(4403);
    await jest.advanceTimersByTimeAsync(120_000);
    expect(FakeWebSocket.opened).toHaveLength(2);
    expect(refused.refresh).not.toHaveBeenCalled();
  });

  it('tries again when the renewal itself failed', async () => {
    const { live } = connection({ refresh: jest.fn(() => Promise.reject(new Error('offline'))) });
    live.start();
    latest().end(4401);
    await jest.advanceTimersByTimeAsync(1_000);
    expect(FakeWebSocket.opened).toHaveLength(2);
    live.stop();
  });

  it('no longer listens to a connection it has closed', () => {
    const { live, onMessage } = connection();
    live.start();
    const closed = latest();
    closed.open();
    closed.say('auth.ok');
    live.stop();
    live.start();
    closed.say('notification.created');
    closed.end(1006);
    jest.advanceTimersByTime(120_000);
    expect(onMessage).not.toHaveBeenCalled();
    expect(FakeWebSocket.opened).toHaveLength(2);
    live.stop();
  });

  it('sends a renewed token on the open connection', () => {
    let token = 'access-1';
    const { live } = connection({ accessToken: () => token });
    live.start();
    live.renew();
    expect(latest().sent).toHaveLength(0);
    latest().open();
    token = 'access-2';
    live.renew();
    expect(latest().sent.at(-1)).toEqual({ type: 'auth', data: { access_token: 'access-2' } });
    live.stop();
  });
});
