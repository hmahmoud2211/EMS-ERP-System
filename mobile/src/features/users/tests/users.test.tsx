import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap, page, syntheticAccount } from '@tests/utils/fixtures';
import { answerApi, apiRequests, requestsTo } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const ALICE = syntheticAccount('alice');
const BOB = syntheticAccount('bob', { status: 'suspended' });
const CAROL = syntheticAccount('carol', { locked_until: '2099-01-01T12:00:00Z' });
const MANAGER = adminBootstrap({ 'users.view': 'organization', 'users.create': 'organization' }, [
  'users',
]);
const typing = () => act(async () => jest.advanceTimersByTime(300));

describe('the users list', () => {
  it('opens from Modules, and shows who is suspended or locked out', async () => {
    answerApi(apiRoutes({ 'get /users': page([ALICE, BOB, CAROL]) }, { '/me/bootstrap': MANAGER }));
    const router = await startApp('/work');
    await fireEvent.press(await screen.findByRole('button', { name: 'Users' }));

    await waitFor(() => expect(router.getPathname()).toBe('/admin/users'));
    expect(
      await screen.findByRole('button', { name: 'Alice (synthetic), alice@example.test' }),
    ).toBeOnTheScreen();
    expect(
      screen.getByRole('button', { name: 'Bob (synthetic), bob@example.test, Suspended' }),
    ).toBeOnTheScreen();
    expect(
      screen.getByRole('button', { name: 'Carol (synthetic), carol@example.test, Locked' }),
    ).toBeOnTheScreen();
    expect(requestsTo('get', '/users')[0]?.params).toEqual({
      limit: 30,
      sort: 'display_name',
      include_total: true,
    });
    expect(screen.getByRole('button', { name: 'New user' })).toBeOnTheScreen();
  });

  it('sorts on the API, from the sheet that says the order now', async () => {
    answerApi(apiRoutes({ 'get /users': page([ALICE, BOB]) }, { '/me/bootstrap': MANAGER }));
    await startApp('/admin/users');
    await fireEvent.press(await screen.findByRole('button', { name: 'Sort by: Name' }));
    expect(await screen.findByRole('button', { name: 'Name', selected: true })).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Latest sign-in' }));

    await waitFor(() =>
      expect(requestsTo('get', '/users').at(-1)?.params).toMatchObject({ sort: '-last_login_at' }),
    );
    expect(
      await screen.findByRole('button', { name: 'Sort by: Latest sign-in' }),
    ).toBeOnTheScreen();
  });

  it('searches on the API once typing pauses, and clears the search', async () => {
    answerApi(
      apiRoutes(
        { 'get /users': (config) => page(config.params?.q === 'ali' ? [ALICE] : []) },
        { '/me/bootstrap': MANAGER },
      ),
    );
    await startApp('/admin/users');
    await fireEvent.changeText(await screen.findByLabelText('Search by name or email'), ' ali ');
    await typing();

    expect(await screen.findByText('Alice (synthetic)')).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Search by name or email'), 'nobody');
    await typing();
    expect(await screen.findByText('No results')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Clear filters' }));
    await typing();
    expect(await screen.findByText('No users yet')).toBeOnTheScreen();
  });

  it('opens an account, and offers New user only with users.create', async () => {
    answerApi(
      apiRoutes(
        { 'get /users': page([ALICE]), 'get /users/alice': { status: 200, data: ALICE } },
        { '/me/bootstrap': adminBootstrap({ 'users.view': 'organization' }) },
      ),
    );
    const router = await startApp('/admin/users');
    const alice = await screen.findByRole('button', { name: /^Alice/ });
    expect(screen.queryByRole('button', { name: 'New user' })).not.toBeOnTheScreen();
    await fireEvent.press(alice);

    await waitFor(() => expect(router.getPathname()).toBe('/admin/users/alice'));
    expect(await screen.findByRole('header', { name: 'Alice (synthetic)' })).toBeOnTheScreen();
  });

  it('shows no access without users.view, and asks the API nothing', async () => {
    answerApi(apiRoutes({}));
    await startApp('/admin/users');

    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(apiRequests.filter((request) => request.url?.startsWith('/users'))).toEqual([]);
  });

  it('offers to try again when the list fails to load', async () => {
    const limited = envelope('rate_limited', 'Too many requests. Try again in a minute.');
    answerApi(
      apiRoutes({ 'get /users': { status: 429, data: limited } }, { '/me/bootstrap': MANAGER }),
    );
    await startApp('/admin/users');

    expect(await screen.findByText('Too many requests. Try again in a minute.')).toBeOnTheScreen();
    answerApi(apiRoutes({ 'get /users': page([ALICE]) }, { '/me/bootstrap': MANAGER }));
    await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByText('Alice (synthetic)')).toBeOnTheScreen();
  });
});
