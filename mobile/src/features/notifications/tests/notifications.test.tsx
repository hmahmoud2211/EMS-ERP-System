import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { ORG_ID } from '@tests/utils/bootstrap';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { FakeWebSocket } from '@tests/utils/fakeWebSocket';
import { live, liveSocket } from '@tests/utils/liveSocket';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { focusManager } from '@tanstack/react-query';
import { router as navigation } from 'expo-router';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';
import { useAuthStore } from '@/stores/authStore';

import type { NotificationRead, TypePreferences } from '../api/notificationsApi';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const REQUEST_ID = '0199f0a0-0000-7000-8000-000000000001';

function synthetic(id: string, overrides: Partial<NotificationRead> = {}): NotificationRead {
  return {
    id,
    type_code: 'approvals.completed',
    title: 'Your request was approved',
    body: 'REQ-2026-0001',
    entity_type: 'approvals.generic_request',
    entity_id: REQUEST_ID,
    link: `/requests/${REQUEST_ID}`,
    priority: 'normal',
    read_at: null,
    created_at: '2026-12-15T08:00:00Z',
    ...overrides,
  };
}

const PREFERENCES: TypePreferences[] = [
  {
    type_code: 'approvals.completed',
    title: 'Your request was decided',
    channels: [
      { channel: 'email', enabled: true, available: true, locked: false },
      { channel: 'push', enabled: true, available: false, locked: false },
    ],
  },
  {
    type_code: 'documents.expiring',
    title: 'A document expires soon',
    channels: [{ channel: 'email', enabled: true, available: true, locked: true }],
  },
];

const MEMBER = adminBootstrap({}, ['notifications']);

function notificationsApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  bootstrap: MockAnswer = MEMBER,
) {
  return apiRoutes(
    {
      'get /notifications': page([synthetic('n-1')]),
      'get /notifications/unread-count': ok({ unread: 1 }),
      'post /notifications/n-1/actions/read': ok(synthetic('n-1', { read_at: '2026-12-15' })),
      'post /notifications/actions/read-all': ok({ marked: 1 }),
      'get /me/notification-preferences': ok(PREFERENCES),
      ...routes,
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('notifications', () => {
  it('shows what is new, and opening one marks it read and opens its record', async () => {
    answerApi(notificationsApi());
    const router = await startApp('/notifications');

    expect(await screen.findByRole('button', { name: 'Activity, 1 waiting' })).toBeOnTheScreen();
    const row = await screen.findByRole('button', { name: /^New, Your request was approved, REQ/ });
    expect(requestsTo('get', '/notifications')[0]?.params).toMatchObject({ read_at__isnull: true });
    await fireEvent.press(row);
    await waitFor(() => expect(router.getPathname()).toBe(`/requests/${REQUEST_ID}`));
    expect(requestsTo('post', '/notifications/n-1/actions/read')).toHaveLength(1);
  });

  it('opens nothing for a link it doesn’t know, and doesn’t mark a read one again', async () => {
    const read = synthetic('n-2', { link: '/admin/users', read_at: '2026-12-15T09:00:00Z' });
    answerApi(notificationsApi({ 'get /notifications': page([read]) }));
    const router = await startApp('/notifications');
    await fireEvent.press(await screen.findByRole('tab', { name: 'All' }));
    await fireEvent.press(await screen.findByRole('button', { name: /^Your request was/ }));
    expect(router.getPathname()).toBe('/notifications');
    expect(requestsTo('post', '/notifications/n-2/actions/read')).toHaveLength(0);
  });

  it('marks one read without opening it, from behind its row', async () => {
    answerApi(notificationsApi());
    const router = await startApp('/notifications');
    const row = await screen.findByRole('button', { name: /^New, Your request was approved/ });
    // The same action as the swipe, which a screen reader offers on the row.
    expect(row.props.accessibilityActions).toEqual([{ name: 'swipe', label: 'Mark as read' }]);
    await fireEvent(row, 'accessibilityAction', { nativeEvent: { actionName: 'swipe' } });
    await waitFor(() =>
      expect(requestsTo('post', '/notifications/n-1/actions/read')).toHaveLength(1),
    );
    expect(router.getPathname()).toBe('/notifications');
  });

  it('marks everything read', async () => {
    answerApi(notificationsApi());
    await startApp('/notifications');
    await fireEvent.press(await screen.findByRole('button', { name: 'Mark all as read' }));
    await waitFor(() =>
      expect(requestsTo('post', '/notifications/actions/read-all')).toHaveLength(1),
    );
  });

  it('has no tab and no live connection while the module is off', async () => {
    answerApi(notificationsApi({}, adminBootstrap({})));
    await startApp('/home');
    expect(await screen.findByRole('button', { name: 'My profile' })).toBeOnTheScreen();
    expect(screen.queryByText('Recent activity')).toBeNull();
    expect(screen.queryByRole('button', { name: /^Activity/ })).toBeNull();
    expect(FakeWebSocket.opened).toHaveLength(0);
  });
});

describe('recent activity on Home', () => {
  it('has the latest, each a press away, and the way to all of them', async () => {
    const left = synthetic('n-2', {
      type_code: 'attendance.day_left_open',
      title: 'You didn’t check out',
      priority: 'high',
      link: null,
      read_at: '2026-12-15T09:00:00Z',
    });
    answerApi(notificationsApi({ 'get /notifications': page([synthetic('n-1'), left]) }));
    const router = await startApp('/home');
    const row = await screen.findByRole('button', { name: /^New, Your request was approved, REQ/ });
    expect(screen.getByRole('button', { name: /^You didn’t check out, REQ/ })).toBeOnTheScreen();
    expect(requestsTo('get', '/notifications')[0]?.params).toMatchObject({ limit: 5 });
    await fireEvent.press(row);
    await waitFor(() => expect(router.getPathname()).toBe(`/requests/${REQUEST_ID}`));
    expect(requestsTo('post', '/notifications/n-1/actions/read')).toHaveLength(1);
    await act(() => navigation.back());
    await fireEvent.press(await screen.findByRole('button', { name: 'See all notifications' }));
    await waitFor(() => expect(router.getPathname()).toBe('/notifications'));
  });

  it('says so when there is nothing yet, and what waits is said of the bell', async () => {
    answerApi(notificationsApi({ 'get /notifications': page([]) }));
    const router = await startApp('/home');
    expect(await screen.findByText('No notifications yet')).toBeOnTheScreen();
    await fireEvent.press(await screen.findByRole('button', { name: 'Notifications, 1 waiting' }));
    await waitFor(() => expect(router.getPathname()).toBe('/notifications'));
  });
});

describe('live updates', () => {
  it('refetch the list and the count for this organization only', async () => {
    let unread = 1;
    answerApi(notificationsApi({ 'get /notifications/unread-count': () => ok({ unread }) }));
    await startApp('/home');
    expect(await screen.findByRole('button', { name: 'Activity, 1 waiting' })).toBeOnTheScreen();
    expect(liveSocket()?.url).toBe('wss://api.example.test/api/v1/ws');
    await live((socket) => socket.open());
    expect(liveSocket()?.sent[0]).toMatchObject({ type: 'auth' });
    await live((socket) => socket.say('auth.ok'));

    unread = 2;
    const asked = requestsTo('get', '/notifications/unread-count').length;
    await live((socket) => socket.say('notification.created', { organization_id: 'another' }));
    expect(requestsTo('get', '/notifications/unread-count')).toHaveLength(asked);
    await live((socket) => socket.say('notification.created', { organization_id: ORG_ID }));
    expect(await screen.findByRole('button', { name: 'Activity, 2 waiting' })).toBeOnTheScreen();
  });

  it('stop in the background, and catch up once back', async () => {
    let unread = 1;
    answerApi(notificationsApi({ 'get /notifications/unread-count': () => ok({ unread }) }));
    await startApp('/home');
    await screen.findByRole('button', { name: 'Activity, 1 waiting' });
    await live((socket) => socket.open());
    await live((socket) => socket.say('auth.ok'));

    await act(async () => focusManager.setFocused(false));
    expect(liveSocket()?.closed).toBe(true);
    expect(FakeWebSocket.opened).toHaveLength(1);
    unread = 2;
    await act(async () => focusManager.setFocused(true));
    expect(FakeWebSocket.opened).toHaveLength(2);
    await live((socket) => socket.open());
    await live((socket) => socket.say('auth.ok'));
    expect(await screen.findByRole('button', { name: 'Activity, 2 waiting' })).toBeOnTheScreen();
  });

  it('go on with a renewed token', async () => {
    answerApi(notificationsApi());
    await startApp('/home');
    await screen.findByRole('button', { name: /^Activity/ });
    await live((socket) => socket.open());
    await act(async () => useAuthStore.setState({ accessToken: 'access-9' }));
    expect(FakeWebSocket.opened).toHaveLength(1);
    expect(liveSocket()?.sent.at(-1)).toEqual({
      type: 'auth',
      data: { access_token: 'access-9' },
    });
  });
});

describe('notification preferences', () => {
  it('offers the ways the organization sends each kind, and saves a change', async () => {
    const url = '/me/notification-preferences';
    answerApi(notificationsApi({ [`put ${url}`]: ok(PREFERENCES) }));
    await startApp('/settings/notifications');
    expect(await screen.findByText('Your request was decided')).toBeOnTheScreen();
    const [email, mandatory] = screen.getAllByRole('switch', { name: 'Email' });
    expect(screen.queryByRole('switch', { name: 'Push notification' })).toBeNull();
    expect(mandatory).toBeDisabled();
    await fireEvent(email!, 'valueChange', false);
    await waitFor(() => expect(requestsTo('put', url)).toHaveLength(1));
    expect(JSON.parse(String(requestsTo('put', url)[0]?.data))).toEqual({
      changes: [{ type_code: 'approvals.completed', channel: 'email', enabled: false }],
    });
  });

  it('says why a change failed', async () => {
    const url = '/me/notification-preferences';
    const refused = { status: 409, data: envelope('conflict', 'Not now.') };
    answerApi(notificationsApi({ [`put ${url}`]: refused }));
    await startApp('/settings/notifications');
    await fireEvent((await screen.findAllByRole('switch'))[0]!, 'valueChange', false);
    expect(await screen.findByText('Not now.')).toBeOnTheScreen();
  });
});
