import { apiWith, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { loadSession, saveSession } from '@/storage/sessionStorage';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(resetApp);

const requestsTo = (url: string) => apiRequests.filter((request) => request.url === url);
const bodyOf = (url: string) => JSON.parse(String(requestsTo(url).at(-1)?.data)) as unknown;

async function typeNewPassword(password: string, repeat = password) {
  await fireEvent.changeText(screen.getByLabelText('New password, required'), password);
  await fireEvent.changeText(screen.getByLabelText('Repeat the new password, required'), repeat);
}

describe('forgot password', () => {
  it('opens from sign-in, sends the identifier, and answers the same either way', async () => {
    const router = await startApp('/login');
    await fireEvent.press(await screen.findByRole('button', { name: 'Forgot password?' }));
    await waitFor(() => expect(router.getPathname()).toBe('/forgot-password'));

    answerApi(apiWith({ '/auth/password-reset/request': { status: 202 } }));
    await fireEvent.changeText(
      screen.getByLabelText('Email or employee code, required'),
      ' E-1001 ',
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Send link' }));

    expect(await screen.findByRole('header', { name: 'Check your email' })).toBeOnTheScreen();
    expect(bodyOf('/auth/password-reset/request')).toEqual({ identifier: 'E-1001' });
    await fireEvent.press(screen.getByRole('button', { name: 'Back to sign in' }));
    await waitFor(() => expect(router.getPathname()).toBe('/login'));
  });

  it('checks the field when it loses focus', async () => {
    await startApp('/forgot-password');
    await fireEvent(screen.getByLabelText('Email or employee code, required'), 'blur');
    expect(await screen.findByText('Enter your email or employee code.')).toBeOnTheScreen();
  });

  it('asks for an identifier before sending, and shows the API’s refusal', async () => {
    await startApp('/forgot-password');
    await fireEvent.press(await screen.findByRole('button', { name: 'Send link' }));
    expect(await screen.findByText('Enter your email or employee code.')).toBeOnTheScreen();
    expect(requestsTo('/auth/password-reset/request')).toHaveLength(0);

    answerApi(
      apiWith({
        '/auth/password-reset/request': {
          status: 429,
          data: envelope('rate_limited', 'Too many attempts. Try again later.'),
        },
      }),
    );
    await fireEvent.changeText(
      screen.getByLabelText('Email or employee code, required'),
      'a@ems-demo.example',
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Send link' }));
    expect(await screen.findByRole('alert')).toHaveAccessibleName(
      'Too many attempts. Try again later.',
    );
  });
});

describe('reset password', () => {
  it('sets the new password from the link, and forgets this device’s session', async () => {
    await saveSession(SAVED_SESSION);
    answerApi(apiWith({ '/auth/password-reset/confirm': { status: 204 } }));
    const router = await startApp('/reset-password?token=reset-1');

    await typeNewPassword('synthetic-new-pass-1');
    await fireEvent.press(screen.getByRole('button', { name: 'Set password' }));

    expect(await screen.findByRole('header', { name: 'Password changed' })).toBeOnTheScreen();
    expect(bodyOf('/auth/password-reset/confirm')).toEqual({
      token: 'reset-1',
      new_password: 'synthetic-new-pass-1',
    });
    expect(await loadSession()).toBeNull();
    await fireEvent.press(screen.getByRole('button', { name: 'Sign in' }));
    await waitFor(() => expect(router.getPathname()).toBe('/login'));
  });

  it('checks the two passwords match, and shows the policy’s refusal on the field', async () => {
    await startApp('/reset-password?token=reset-1');
    await typeNewPassword('synthetic-new-pass-1', 'synthetic-new-pass-2');
    await fireEvent.press(screen.getByRole('button', { name: 'Set password' }));
    expect(await screen.findByText("The passwords don't match.")).toBeOnTheScreen();
    await typeNewPassword('short-1');
    await fireEvent.press(screen.getByRole('button', { name: 'Set password' }));
    expect(await screen.findByText('Use at least 10 characters.')).toBeOnTheScreen();
    expect(requestsTo('/auth/password-reset/confirm')).toHaveLength(0);

    const tooShort = { field: 'new_password', code: 'too_short', message: 'Use 14 characters.' };
    answerApi(
      apiWith({
        '/auth/password-reset/confirm': {
          status: 422,
          data: envelope('validation_error', 'Check the fields.', [tooShort]),
        },
      }),
    );
    await typeNewPassword('synthetic-new-pass-1');
    await fireEvent.press(screen.getByRole('button', { name: 'Set password' }));
    expect(await screen.findByText('Use 14 characters.')).toBeOnTheScreen();
    expect(screen.queryByText('Check the fields.')).toBeNull();
  });

  it('offers a new link when the link was used or expired', async () => {
    answerApi(
      apiWith({
        '/auth/password-reset/confirm': { status: 400, data: envelope('auth.reset_token_invalid') },
      }),
    );
    const router = await startApp('/reset-password?token=used-1');
    await typeNewPassword('synthetic-new-pass-1');
    await fireEvent.press(screen.getByRole('button', { name: 'Set password' }));

    expect(await screen.findByRole('header', { name: "This link doesn't work" })).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Get a new link' }));
    await waitFor(() => expect(router.getPathname()).toBe('/forgot-password'));
  });

  it('says a link without a token does not work, without asking the API', async () => {
    await startApp('/reset-password');
    expect(await screen.findByRole('header', { name: "This link doesn't work" })).toBeOnTheScreen();
    expect(requestsTo('/auth/password-reset/confirm')).toHaveLength(0);
  });
});
