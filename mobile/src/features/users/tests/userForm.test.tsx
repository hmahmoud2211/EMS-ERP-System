import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap, page, syntheticAccount } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const ADMIN = adminBootstrap({
  'users.view': 'organization',
  'users.create': 'organization',
  'users.update': 'organization',
});
const sent = (method: string, url: string) =>
  requestsTo(method, url).map((request) => JSON.parse(String(request.data)));

describe('a new user', () => {
  it('checks the fields, then creates the account and opens it', async () => {
    const erin = syntheticAccount('erin');
    answerApi(
      apiRoutes(
        {
          'get /users': page([]),
          'post /users': { status: 201, data: erin },
          'get /users/erin': { status: 200, data: erin },
        },
        { '/me/bootstrap': ADMIN },
      ),
    );
    const router = await startApp('/admin/users');
    await fireEvent.press(await screen.findByRole('button', { name: 'New user' }));
    await waitFor(() => expect(router.getPathname()).toBe('/admin/users/new'));

    await fireEvent.changeText(await screen.findByLabelText('Email, required'), 'not-an-email');
    await fireEvent.changeText(screen.getByLabelText('Temporary password, required'), 'short');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(
      await screen.findByText('Enter an email address, such as name@example.com.'),
    ).toBeOnTheScreen();
    expect(screen.getByText('Use at least 10 characters.')).toBeOnTheScreen();
    expect(screen.getByText('Fill in this field.')).toBeOnTheScreen();
    expect(sent('post', '/users')).toEqual([]);

    await fireEvent.changeText(screen.getByLabelText('Name, required'), ' Erin (synthetic) ');
    await fireEvent.changeText(screen.getByLabelText('Email, required'), 'erin@example.test');
    await fireEvent.changeText(
      screen.getByLabelText('Temporary password, required'),
      'amber-harbor-lantern',
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    await waitFor(() => expect(router.getPathname()).toBe('/admin/users/erin'));
    expect(await screen.findByText('User created')).toBeOnTheScreen();
    expect(sent('post', '/users')).toEqual([
      {
        email: 'erin@example.test',
        display_name: 'Erin (synthetic)',
        phone: null,
        preferred_locale: null,
        password: 'amber-harbor-lantern',
        must_change_password: true,
      },
    ]);
  });

  it('shows the API’s answer on its field', async () => {
    const taken = envelope('conflict', 'Check the highlighted fields.', [
      { field: 'email', code: 'duplicate', message: 'An account already uses this email.' },
    ]);
    answerApi(
      apiRoutes({ 'post /users': { status: 409, data: taken } }, { '/me/bootstrap': ADMIN }),
    );
    await startApp('/admin/users/new');
    await fireEvent.changeText(await screen.findByLabelText('Name, required'), 'Erin (synthetic)');
    await fireEvent.changeText(screen.getByLabelText('Email, required'), 'erin@example.test');
    await fireEvent.changeText(
      screen.getByLabelText('Temporary password, required'),
      'amber-harbor-lantern',
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('An account already uses this email.')).toBeOnTheScreen();
  });

  it('shows no access without users.create', async () => {
    answerApi(apiRoutes({}, { '/me/bootstrap': adminBootstrap({ 'users.view': 'organization' }) }));
    await startApp('/admin/users/new');

    expect(await screen.findByText('No access')).toBeOnTheScreen();
  });
});

describe('editing a user', () => {
  it('starts from the account, and saves with the version it loaded', async () => {
    const frank = syntheticAccount('frank', { phone: '+20 100 000 0000', preferred_locale: 'en' });
    answerApi(
      apiRoutes(
        {
          'get /users/frank': { status: 200, data: frank },
          'patch /users/frank': { status: 200, data: { ...frank, version: 4 } },
        },
        { '/me/bootstrap': ADMIN },
      ),
    );
    const router = await startApp('/admin/users/frank');
    await fireEvent.press(await screen.findByRole('button', { name: 'Edit' }));
    await waitFor(() => expect(router.getPathname()).toBe('/admin/users/frank/edit'));

    expect(await screen.findByDisplayValue('frank@example.test')).toBeOnTheScreen();
    expect(screen.queryByLabelText('Temporary password, required')).not.toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Phone'), '');
    await fireEvent.press(screen.getByRole('button', { name: 'Language: English' }));
    await fireEvent.press(screen.getByRole('button', { name: "The organization's default" }));
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    await waitFor(() => expect(router.getPathname()).toBe('/admin/users/frank'));
    expect(await screen.findByText('Saved')).toBeOnTheScreen();
    expect(sent('patch', '/users/frank')).toEqual([
      {
        version: 3,
        email: 'frank@example.test',
        display_name: 'Frank (synthetic)',
        phone: null,
        preferred_locale: null,
      },
    ]);
  });

  it('goes to the account when opened from a link', async () => {
    const frank = syntheticAccount('frank');
    answerApi(
      apiRoutes(
        {
          'get /users/frank': { status: 200, data: frank },
          'patch /users/frank': { status: 200, data: frank },
        },
        { '/me/bootstrap': ADMIN },
      ),
    );
    const router = await startApp('/admin/users/frank/edit');
    await fireEvent.press(await screen.findByRole('button', { name: 'Save' }));

    await waitFor(() => expect(router.getPathname()).toBe('/admin/users/frank'));
  });
});
