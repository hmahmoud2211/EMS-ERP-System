import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Keyboard } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const PERMISSIONS = {
  'approvals.requests.create': 'own',
  'approvals.tasks.act': 'own',
  'documents.view': 'all',
  'documents.create': 'all',
};
const MODULES = ['approvals', 'notifications', 'documents'];

function navigationApi(permissions: Record<string, string> = PERMISSIONS, modules = MODULES) {
  return apiRoutes(
    {
      'get /notifications': page([]),
      'get /notifications/unread-count': ok({ unread: 2 }),
      'get /approval-tasks/pending-count': ok({ pending: 3 }),
      'get /approval-requests': page([]),
      'get /request-types': page([]),
    },
    { '/me/bootstrap': adminBootstrap(permissions, modules) },
  );
}

const selected = (name: string | RegExp) =>
  screen.getByRole('button', { name }).props.accessibilityState;

describe('the floating navigation', () => {
  it('counts what waits in both of Activity’s lists, and says where the user is', async () => {
    answerApi(navigationApi());
    const router = await startApp('/home');

    const activity = await screen.findByRole('button', { name: 'Activity, 5 waiting' });
    expect(selected('Home')).toEqual({ selected: true });
    await fireEvent.press(activity);
    await waitFor(() => expect(router.getPathname()).toBe('/notifications'));
    expect(selected(/^Activity/)).toEqual({ selected: true });
    expect(selected('Home')).toEqual({ selected: false });
  });

  it('switches between Activity’s lists, and returns to the one it was left on', async () => {
    answerApi(navigationApi());
    const router = await startApp('/notifications');
    expect(await screen.findByRole('header', { name: 'Notifications' })).toBeOnTheScreen();

    await fireEvent.press(await screen.findByRole('button', { name: 'Requests, 3 waiting' }));
    await waitFor(() => expect(router.getPathname()).toBe('/requests'));
    expect(screen.getByRole('header', { name: 'Requests' })).toBeOnTheScreen();

    await fireEvent.press(screen.getByRole('button', { name: 'Profile' }));
    await waitFor(() => expect(router.getPathname()).toBe('/more'));
    await fireEvent.press(screen.getByRole('button', { name: /^Activity/ }));
    await waitFor(() => expect(router.getPathname()).toBe('/requests'));
  });

  it('names Activity’s only list while the other is off', async () => {
    answerApi(navigationApi({}, ['notifications']));
    await startApp('/notifications');

    expect(await screen.findByRole('header', { name: 'Notifications' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Requests/ })).toBeNull();
  });

  it('leaves while the keyboard is up', async () => {
    const listeners = new Map<string, (event: never) => void>();
    jest.spyOn(Keyboard, 'addListener').mockImplementation((event, listener) => {
      listeners.set(event, listener as (event: never) => void);
      return { remove: jest.fn() } as never;
    });
    answerApi(navigationApi());
    await startApp('/home');
    await screen.findByRole('button', { name: 'Home' });

    const emit = (event: string) => act(() => listeners.get(event)!(undefined as never));
    const layer = screen.getByTestId('bottom-nav');
    expect(layer).toHaveProp('pointerEvents', 'box-none');
    await emit([...listeners.keys()].find((event) => /Show$/.test(event))!);
    expect(layer).toHaveProp('pointerEvents', 'none');
    await emit([...listeners.keys()].find((event) => /Hide$/.test(event))!);
    expect(layer).toHaveProp('pointerEvents', 'box-none');
  });
});

describe('quick actions', () => {
  it('offers what the user may start, and starts it', async () => {
    answerApi(navigationApi());
    // From anywhere; Home also has the first few of them beside its widgets.
    const router = await startApp('/more');
    await fireEvent.press(await screen.findByRole('button', { name: 'Quick actions' }));

    expect(await screen.findByRole('button', { name: 'New request' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Upload a document' })).toBeOnTheScreen();
    // Not theirs to start: no permission, no module, and no employee record.
    for (const name of ['New employee', 'New event', 'Ask for leave', 'Check in or out']) {
      expect(screen.queryByRole('button', { name })).toBeNull();
    }
    await fireEvent.press(screen.getByRole('button', { name: 'New request' }));
    await waitFor(() => expect(router.getPathname()).toBe('/requests/new'));
  });

  it('offers leave to whoever has an employee record', async () => {
    const leaveApi = (balances: MockAnswer) =>
      apiRoutes(
        { 'get /me/leave-balances': balances },
        { '/me/bootstrap': adminBootstrap({}, ['leave', 'approvals']) },
      );
    answerApi(leaveApi({ status: 404, data: envelope('not_found') }));
    await startApp('/home');
    expect(await screen.findByRole('button', { name: 'My profile' })).toBeOnTheScreen();
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Quick actions' })).toBeNull());
    await settleApp();

    await resetApp();
    await saveSession(SAVED_SESSION);
    answerApi(leaveApi(ok({ leave_year: null, balances: [] })));
    const router = await startApp('/home');
    // Home offers it by itself too, once the API says that there is one.
    await fireEvent.press(await screen.findByRole('button', { name: 'Ask for leave' }));
    await waitFor(() => expect(router.getPathname()).toBe('/leave/requests/new'));
  });
});
