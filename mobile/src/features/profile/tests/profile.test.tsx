import { apiWith, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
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

const requestsTo = (url: string) => apiRequests.filter((request) => request.url === url);
const bootstrapOf = (user: Parameters<typeof syntheticUser>[0]): MockAnswer => ({
  status: 200,
  data: syntheticBootstrap({ user: syntheticUser(user) }),
});

describe('my profile', () => {
  it('opens from More and shows the account, with dates in its time zone', async () => {
    answerApi(
      apiWith({
        '/me/bootstrap': bootstrapOf({
          phone: '+20 100 000 0000',
          timezone: 'Asia/Tokyo',
          last_login_at: '2026-03-01T00:00:00Z',
          email_verified_at: '2026-01-01T00:00:00Z',
        }),
      }),
    );
    const router = await startApp('/more');
    await fireEvent.press(
      await screen.findByRole('button', { name: 'Test User (synthetic), your profile' }),
    );

    await waitFor(() => expect(router.getPathname()).toBe('/profile'));
    expect(await screen.findByRole('header', { name: 'Test User (synthetic)' })).toBeOnTheScreen();
    expect(screen.getByText('⁦+20 100 000 0000⁩')).toBeOnTheScreen();
    expect(screen.getByText('Verified')).toBeOnTheScreen();
    expect(screen.getByText('Staff')).toBeOnTheScreen();
    expect(screen.getByText('1 Mar 2026, 09:00')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Send link' })).not.toBeOnTheScreen();
  });

  it('offers to verify an unverified email', async () => {
    answerApi(apiWith({ '/me/email-verification': { status: 202 } }));
    await startApp('/profile');

    expect(await screen.findByText('Not verified')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Send link' }));

    expect(await screen.findByText('We sent a new link to your email.')).toBeOnTheScreen();
    expect(requestsTo('/me/email-verification')).toHaveLength(1);
  });

  it("shows the API's answer when the email is verified meanwhile", async () => {
    const verified = envelope('auth.email_already_verified', 'This email is already verified.');
    answerApi(apiWith({ '/me/email-verification': { status: 409, data: verified } }));
    await startApp('/profile');

    await fireEvent.press(await screen.findByRole('button', { name: 'Send link' }));
    expect(await screen.findByText('This email is already verified.')).toBeOnTheScreen();
  });
});

describe('edit phone', () => {
  const updated = (phone: string | null): MockAnswer => ({
    status: 200,
    data: syntheticUser({ phone, version: 2 }),
  });

  it('saves the phone with the account version and shows it on the profile', async () => {
    answerApi(apiWith({ '/me': updated('+20 100 000 0000') }));
    const router = await startApp('/profile');
    await fireEvent.press(await screen.findByRole('button', { name: 'Edit phone' }));
    await waitFor(() => expect(router.getPathname()).toBe('/profile/edit'));

    await fireEvent.changeText(screen.getByLabelText('Phone'), ' +20 100 000 0000 ');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    await waitFor(() => expect(router.getPathname()).toBe('/profile'));
    expect(await screen.findByText('Saved')).toBeOnTheScreen();
    expect(await screen.findByText('⁦+20 100 000 0000⁩')).toBeOnTheScreen();
    const sent = requestsTo('/me');
    expect(sent.map((request) => [request.method, JSON.parse(String(request.data))])).toEqual([
      ['patch', { phone: '+20 100 000 0000', version: 1 }],
    ]);
  });

  it('removes the phone when the field is emptied', async () => {
    answerApi(apiWith({ '/me/bootstrap': bootstrapOf({ phone: '+20 1' }), '/me': updated(null) }));
    const router = await startApp('/profile/edit');
    await fireEvent.changeText(await screen.findByLabelText('Phone'), '');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    await waitFor(() => expect(requestsTo('/me')).toHaveLength(1));
    expect(JSON.parse(String(requestsTo('/me')[0]?.data))).toEqual({ phone: null, version: 1 });
    await waitFor(() => expect(router.getPathname()).not.toBe('/profile/edit'));
  });

  it('checks the format before sending anything', async () => {
    await startApp('/profile/edit');
    await fireEvent.changeText(await screen.findByLabelText('Phone'), 'call me');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText(/Enter a phone number/)).toBeOnTheScreen();
    expect(requestsTo('/me')).toHaveLength(0);
  });

  it("shows the API's field error, and reloads the account after a version conflict", async () => {
    const invalid = envelope('validation_error', 'Invalid', [
      { field: 'phone', code: 'invalid_format', message: 'Not a phone number.' },
    ]);
    answerApi(apiWith({ '/me': { status: 422, data: invalid } }));
    await startApp('/profile/edit');
    await fireEvent.changeText(await screen.findByLabelText('Phone'), '+20 100');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('Not a phone number.')).toBeOnTheScreen();

    const conflict = envelope('version_conflict', 'Someone changed this meanwhile.');
    answerApi(apiWith({ '/me': { status: 409, data: conflict } }));
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('Someone changed this meanwhile.')).toBeOnTheScreen();
    // The account changed elsewhere: it is loaded again, with its new version.
    await waitFor(() => expect(requestsTo('/me/bootstrap')).toHaveLength(1));
  });
});
