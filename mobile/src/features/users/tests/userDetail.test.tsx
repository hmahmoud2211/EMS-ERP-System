import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { syntheticUser } from '@tests/utils/bootstrap';
import { adminBootstrap, syntheticAccount } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert, type AlertButton } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const EVERYTHING = adminBootstrap({
  'users.view': 'organization',
  'users.update': 'organization',
  'users.suspend': 'organization',
  'users.unlock': 'organization',
  'users.sessions.revoke': 'organization',
  'users.reset_mfa': 'organization',
});
const URL = '/admin/users/dana';
/** The body of the one request to Dana's `action`. */
const sentTo = (action: string) =>
  JSON.parse(String(requestsTo('post', `/users/dana/actions/${action}`)[0]?.data));

/** Answers the confirmation dialog with its button at `index`: 0 cancels, 1 confirms. */
function answerDialogsWith(index: number) {
  return jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
    (buttons as AlertButton[] | undefined)?.[index]?.onPress?.();
  });
}

/** Dana's account and its actions; `reset-mfa` needs a recent sign-in first. */
function danaApi(dana = syntheticAccount('dana'), bootstrap = EVERYTHING): MockHandler {
  let recent = false;
  const updated = { status: 200, data: { ...dana, version: dana.version + 1 } };
  return apiRoutes(
    {
      'get /users/dana': { status: 200, data: dana },
      'post /users/dana/actions/unlock': updated,
      'post /users/dana/actions/suspend': updated,
      'post /users/dana/actions/revoke-sessions': { status: 204 },
      'post /auth/reauthenticate': () => {
        recent = true;
        return { status: 200, data: { valid_for: 300 } };
      },
      'post /users/dana/actions/reset-mfa': () =>
        recent ? updated : { status: 403, data: envelope('reauthentication_required') },
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('an account', () => {
  it('shows its status and details, and the actions the role allows', async () => {
    const dana = syntheticAccount('dana', {
      mfa_enabled: true,
      email_verified_at: null,
      phone: '+20 100 000 0000',
      preferred_locale: 'ar',
      must_change_password: true,
    });
    answerApi(danaApi(dana, adminBootstrap({ 'users.view': 'organization' })));
    await startApp(URL);

    expect(await screen.findByRole('header', { name: 'Dana (synthetic)' })).toBeOnTheScreen();
    expect(screen.getByLabelText('Status: Active')).toBeOnTheScreen();
    expect(screen.getByLabelText('Status: On')).toBeOnTheScreen();
    expect(screen.getByLabelText('Status: Not verified')).toBeOnTheScreen();
    expect(screen.getByText('Must change password at next sign-in')).toBeOnTheScreen();
    expect(screen.getByText('العربية')).toBeOnTheScreen();
    // users.view alone: nothing to do.
    expect(screen.queryByText('Actions')).not.toBeOnTheScreen();
  });

  it('offers each action only when it applies', async () => {
    answerApi(danaApi());
    await startApp(URL);

    expect(await screen.findByRole('button', { name: 'Suspend' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Edit' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Sign out everywhere' })).toBeOnTheScreen();
    // Not locked, not suspended, and no two-step verification to reset.
    expect(screen.queryByRole('button', { name: 'Unlock sign-in' })).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Reactivate' })).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /Reset two-step/ })).not.toBeOnTheScreen();
  });

  it('never offers to suspend one’s own account', async () => {
    const self = syntheticAccount('dana', { id: syntheticUser().id });
    answerApi(
      apiRoutes(
        { [`get /users/dana`]: { status: 200, data: self } },
        { '/me/bootstrap': EVERYTHING },
      ),
    );
    await startApp(URL);

    expect(await screen.findByRole('button', { name: 'Edit' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Suspend' })).not.toBeOnTheScreen();
  });

  it('unlocks a locked account once confirmed, with the version it shows', async () => {
    answerDialogsWith(1);
    answerApi(danaApi(syntheticAccount('dana', { locked_until: '2099-01-01T12:00:00Z' })));
    await startApp(URL);

    expect(await screen.findByText(/^Sign-in locked until/)).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Unlock sign-in' }));
    expect(await screen.findByText('Sign-in unlocked')).toBeOnTheScreen();
    expect(sentTo('unlock')).toEqual({ version: 3 });
    expect(Alert.alert).toHaveBeenCalledWith(
      'Unlock sign-in for Dana (synthetic)?',
      'They can try to sign in again at once.',
      expect.anything(),
      expect.anything(),
    );
  });

  it('sends nothing when a confirmation is cancelled', async () => {
    answerDialogsWith(0);
    answerApi(danaApi());
    await startApp(URL);
    await fireEvent.press(await screen.findByRole('button', { name: 'Sign out everywhere' }));

    await waitFor(() => expect(Alert.alert).toHaveBeenCalled());
    expect(requestsTo('post', '/users/dana/actions/revoke-sessions')).toEqual([]);
  });

  it('suspends with a reason', async () => {
    answerApi(danaApi());
    await startApp(URL);
    await fireEvent.press(await screen.findByRole('button', { name: 'Suspend' }));
    expect(
      await screen.findByRole('header', { name: 'Suspend Dana (synthetic)' }),
    ).toBeOnTheScreen();
    const confirm = screen.getAllByRole('button', { name: 'Suspend' }).at(-1)!;

    await fireEvent.press(confirm);
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Reason, required'), ' Left the project ');
    await fireEvent.press(confirm);

    expect(await screen.findByText('User suspended')).toBeOnTheScreen();
    expect(sentTo('suspend')).toEqual({ version: 3, reason: 'Left the project' });
  });

  it('resets two-step verification after the administrator confirms it’s them', async () => {
    answerDialogsWith(1);
    answerApi(danaApi(syntheticAccount('dana', { mfa_enabled: true })));
    await startApp(URL);
    await fireEvent.press(
      await screen.findByRole('button', { name: 'Reset two-step verification' }),
    );

    await fireEvent.changeText(await screen.findByLabelText('Password'), 'amber-harbor-lantern');
    await fireEvent.press(screen.getByRole('button', { name: 'Confirm' }));
    expect(await screen.findByText('Two-step verification reset')).toBeOnTheScreen();
    expect(requestsTo('post', '/users/dana/actions/reset-mfa')).toHaveLength(2);
  });

  it('shows a failed action, then the newer record', async () => {
    answerDialogsWith(1);
    const conflict = envelope('version_conflict', 'Someone else changed this. Try again.');
    let version = 3;
    answerApi(
      apiRoutes(
        {
          'get /users/dana': () => ({ status: 200, data: syntheticAccount('dana', { version }) }),
          'post /users/dana/actions/revoke-sessions': () => {
            version = 4;
            return { status: 409, data: conflict };
          },
        },
        { '/me/bootstrap': EVERYTHING },
      ),
    );
    await startApp(URL);
    await fireEvent.press(await screen.findByRole('button', { name: 'Sign out everywhere' }));

    expect(await screen.findByText('Someone else changed this. Try again.')).toBeOnTheScreen();
    await waitFor(() => expect(requestsTo('get', '/users/dana')).toHaveLength(2));
  });

  it('offers to try again when the account fails to load', async () => {
    const limited = envelope('rate_limited', 'Too many requests. Try again in a minute.');
    answerApi(
      apiRoutes(
        { 'get /users/dana': { status: 429, data: limited } },
        { '/me/bootstrap': EVERYTHING },
      ),
    );
    await startApp(URL);

    expect(await screen.findByText('Too many requests. Try again in a minute.')).toBeOnTheScreen();
    answerApi(danaApi());
    await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByRole('header', { name: 'Dana (synthetic)' })).toBeOnTheScreen();
  });
});
