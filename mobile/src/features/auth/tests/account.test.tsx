import { apiWith, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { syntheticBootstrap } from '@tests/utils/bootstrap';
import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { envelope, type MockHandler } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert, type AlertButton } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(async () => {
  await settleApp();
  jest.restoreAllMocks();
});
beforeEach(resetApp);

const requestsTo = (url: string) => apiRequests.filter((request) => request.url === url);
const invalidLink = { status: 400, data: envelope('auth.verification_token_invalid') };

describe('verify email', () => {
  it('confirms the link once as it opens, then leads to sign-in', async () => {
    answerApi(apiWith({ '/auth/email-verification/confirm': { status: 204 } }));
    const router = await startApp('/verify-email?token=verify-1');

    expect(await screen.findByRole('header', { name: 'Email verified' })).toBeOnTheScreen();
    expect(requestsTo('/auth/email-verification/confirm')).toHaveLength(1);
    expect(JSON.parse(String(requestsTo('/auth/email-verification/confirm')[0]?.data))).toEqual({
      token: 'verify-1',
    });
    await fireEvent.press(screen.getByRole('button', { name: 'Sign in' }));
    await waitFor(() => expect(router.getPathname()).toBe('/login'));
  });

  it('signed in, refreshes the account it already loaded', async () => {
    await saveSession(SAVED_SESSION);
    // The verification answers only once the account is loaded, so there is a copy to refresh.
    let loaded = () => undefined as void;
    const accountLoaded = new Promise<void>((resolve) => (loaded = resolve));
    const api = apiWith();
    answerApi((config) => {
      if (config.url === '/me/bootstrap') loaded();
      if (config.url === '/auth/email-verification/confirm') {
        return accountLoaded.then(() => ({ status: 204 }));
      }
      return api(config);
    });
    await startApp('/verify-email?token=verify-1');

    await screen.findByRole('header', { name: 'Email verified' });
    await waitFor(() => expect(requestsTo('/me/bootstrap')).toHaveLength(2));
  });

  it('signed in, sends a new link when this one no longer works, then continues Home', async () => {
    await saveSession(SAVED_SESSION);
    answerApi(
      apiWith({
        '/auth/email-verification/confirm': invalidLink,
        '/me/email-verification': { status: 202 },
      }),
    );
    const router = await startApp('/verify-email?token=old-1');

    expect(await screen.findByRole('header', { name: "This link doesn't work" })).toBeOnTheScreen();
    await fireEvent.press(await screen.findByRole('button', { name: 'Send a new link' }));
    expect(await screen.findByRole('alert')).toHaveAccessibleName(
      'We sent a new link to your email.',
    );
    expect(requestsTo('/me/email-verification')).toHaveLength(1);

    await fireEvent.press(screen.getByRole('button', { name: 'Continue' }));
    await waitFor(() => expect(router.getPathname()).toBe('/home'));
  });

  it('signed out, says to sign in for a new link', async () => {
    answerApi(apiWith({ '/auth/email-verification/confirm': invalidLink }));
    await startApp('/verify-email?token=old-1');

    expect(await screen.findByText('Sign in to ask for a new link.')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Send a new link' })).toBeNull();
  });

  it('offers a retry when the API could not be reached', async () => {
    let reachable = false;
    const api = apiWith({ '/auth/email-verification/confirm': { status: 204 } });
    answerApi((config) =>
      config.url === '/auth/email-verification/confirm' && !reachable
        ? 'network-error'
        : api(config),
    );
    await startApp('/verify-email?token=verify-1');

    await fireEvent.press(await screen.findByRole('button', { name: 'Try again' }));
    reachable = true;
    await fireEvent.press(await screen.findByRole('button', { name: 'Try again' }));
    expect(await screen.findByRole('header', { name: 'Email verified' })).toBeOnTheScreen();
  });
});

describe('a password change the administrator asked for', () => {
  // The bootstrap asks for the change until `POST /me/password` makes it.
  function changeRequiredApi(answer: ReturnType<MockHandler> = { status: 204 }): MockHandler {
    let required = true;
    const api = apiWith();
    return (config) => {
      if (config.url === '/me/bootstrap') {
        return { status: 200, data: syntheticBootstrap({ password_change_required: required }) };
      }
      if (config.url === '/me/password') {
        if (answer !== 'network-error' && answer !== 'timeout' && 'status' in answer) {
          required = required && answer.status !== 204;
        }
        return answer;
      }
      return api(config);
    };
  }

  async function typePasswords(current: string, next: string) {
    await fireEvent.changeText(screen.getByLabelText('Current password, required'), current);
    await fireEvent.changeText(screen.getByLabelText('New password, required'), next);
    await fireEvent.changeText(screen.getByLabelText('Repeat the new password, required'), next);
    await fireEvent.press(screen.getByRole('button', { name: 'Change password' }));
  }

  it('holds the user on its screen, then opens Home once the change is made', async () => {
    await saveSession(SAVED_SESSION);
    answerApi(changeRequiredApi());
    const router = await startApp('/home');

    await waitFor(() => expect(router.getPathname()).toBe('/change-password-required'));
    expect(screen.getByRole('header', { name: 'Change your password' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Profile' })).toBeNull();

    await typePasswords('synthetic-old-pass', 'synthetic-new-pass-1');
    await waitFor(() => expect(router.getPathname()).toBe('/home'));
    expect(JSON.parse(String(requestsTo('/me/password')[0]?.data))).toEqual({
      current_password: 'synthetic-old-pass',
      new_password: 'synthetic-new-pass-1',
    });
    expect(await screen.findByRole('alert')).toHaveAccessibleName('Your password was changed.');
  });

  it('shows a wrong current password on its field, and stays', async () => {
    await saveSession(SAVED_SESSION);
    const wrong = { field: 'current_password', code: 'incorrect', message: 'Not your password.' };
    answerApi(
      changeRequiredApi({ status: 422, data: envelope('validation_error', 'Check.', [wrong]) }),
    );
    const router = await startApp('/home');
    await waitFor(() => expect(router.getPathname()).toBe('/change-password-required'));

    await typePasswords('synthetic-wrong', 'synthetic-new-pass-1');
    expect(await screen.findByText('Not your password.')).toBeOnTheScreen();
    expect(router.getPathname()).toBe('/change-password-required');
  });

  it('lets the user sign out instead', async () => {
    await saveSession(SAVED_SESSION);
    answerApi(changeRequiredApi());
    const alert = jest.spyOn(Alert, 'alert');
    const router = await startApp('/home');
    await waitFor(() => expect(router.getPathname()).toBe('/change-password-required'));

    await fireEvent.press(screen.getByRole('button', { name: 'Sign out' }));
    const buttons = alert.mock.calls[0]![2] as AlertButton[];
    await act(async () => buttons.find((button) => button.style === 'cancel')!.onPress!());
    expect(router.getPathname()).toBe('/change-password-required');
    expect(requestsTo('/auth/logout')).toHaveLength(0);

    await fireEvent.press(screen.getByRole('button', { name: 'Sign out' }));
    const again = alert.mock.calls[1]![2] as AlertButton[];
    await act(async () => again.find((button) => button.style === 'destructive')!.onPress!());
    await waitFor(() => expect(router.getPathname()).toBe('/login'));
  });
});

describe('sign-in', () => {
  it('shows the API’s field error on its field', async () => {
    const tooLong = { field: 'identifier', code: 'too_long', message: 'Too long for an email.' };
    answerApi(
      apiWith({
        '/auth/login': { status: 422, data: envelope('validation_error', 'Check.', [tooLong]) },
      }),
    );
    await startApp('/login');
    await fireEvent.changeText(
      await screen.findByLabelText('Email or employee code, required'),
      'a@ems-demo.example',
    );
    await fireEvent.changeText(screen.getByLabelText('Password, required'), 'synthetic-pass');
    await fireEvent.press(screen.getByRole('button', { name: 'Sign in' }));

    expect(await screen.findByText('Too long for an email.')).toBeOnTheScreen();
    expect(screen.queryByText('Check.')).toBeNull();
  });

  it('offers the other language by its own name, and asks before switching direction', async () => {
    const alert = jest.spyOn(Alert, 'alert').mockImplementation(() => undefined);
    await startApp('/login');

    const button = await screen.findByRole('button', { name: 'العربية' });
    expect(button.props.accessibilityHint).toBe("Changes the app's language");
    await fireEvent.press(button);
    expect(alert).toHaveBeenCalledWith(
      'Change the language?',
      expect.stringContaining('العربية'),
      expect.any(Array),
      expect.objectContaining({ cancelable: true }),
    );
  });
});
