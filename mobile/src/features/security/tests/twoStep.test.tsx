import { apiWith, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert, type AlertButton, Linking, Share } from 'react-native';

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

const URL = '/settings/security/two-step';
const SECRET = 'JBSWY3DPEHPK3PXPJBSWY3DP';
const OTPAUTH = `otpauth://totp/EMS%20ERP:test?secret=${SECRET}&issuer=EMS%20ERP`;
const CODES = ['aaaa-1111', 'bbbb-2222', 'cccc-3333'];
const sent = (method: string, url: string) =>
  apiRequests.filter((request) => request.method === method && request.url === url);
const bodyOf = (method: string, url: string) =>
  sent(method, url).map((request) => (request.data ? JSON.parse(String(request.data)) : null));

/**
 * The account's MFA as the API keeps it. Turning it off and new codes need a recent sign-in.
 * `overrides` answers a `METHOD /url` in place of the account.
 */
function mfaApi({
  enabled = false,
  required = false,
  overrides = {},
}: {
  enabled?: boolean;
  required?: boolean;
  overrides?: Record<string, MockAnswer>;
} = {}): MockHandler {
  let on = enabled;
  let confirmed = false;
  const bootstrap = () =>
    syntheticBootstrap({
      user: syntheticUser({ mfa_enabled: on }),
      mfa_enrollment_required: required && !on,
    });
  return (config) => {
    const key = `${config.method?.toUpperCase()} ${config.url}`;
    if (overrides[key]) return overrides[key];
    const stepUp = { status: 403, data: envelope('reauthentication_required') };
    switch (key) {
      case 'GET /me/bootstrap':
        return { status: 200, data: bootstrap() };
      case 'GET /me/mfa':
        return {
          status: 200,
          data: { enabled: on, enrollment_pending: false, recovery_codes_left: on ? 7 : 0 },
        };
      case 'POST /me/mfa/totp':
        return { status: 200, data: { secret: SECRET, otpauth_uri: OTPAUTH } };
      case 'POST /me/mfa/totp/confirm':
        on = true;
        return { status: 200, data: { recovery_codes: CODES } };
      case 'POST /me/mfa/recovery-codes':
        return { status: 200, data: { recovery_codes: CODES } };
      case 'DELETE /me/mfa':
        if (!confirmed) return stepUp;
        on = false;
        return { status: 204 };
      case 'POST /auth/reauthenticate':
        confirmed = true;
        return { status: 200, data: { valid_for: 300 } };
      default:
        return apiWith()(config);
    }
  };
}

function answerDialogsWith(index: number) {
  return jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
    (buttons as AlertButton[] | undefined)?.[index]?.onPress?.();
  });
}

async function enterPassword() {
  await fireEvent.changeText(
    await screen.findByLabelText('Current password, required'),
    'amber-harbor-lantern',
  );
  await fireEvent.press(screen.getByRole('button', { name: 'Continue' }));
}

describe('setting up two-step verification', () => {
  it('asks for the password, shows the key, and turns on with a code', async () => {
    const open = jest.spyOn(Linking, 'openURL').mockResolvedValue(undefined);
    answerApi(mfaApi());
    await startApp(URL);
    await enterPassword();

    expect(await screen.findByText('⁦JBSW Y3DP EHPK 3PXP JBSW Y3DP⁩')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Open in authenticator app' }));
    expect(open).toHaveBeenCalledWith(OTPAUTH);
    await fireEvent.changeText(screen.getByLabelText('Code, required'), ' 123456 ');
    await fireEvent.press(screen.getByRole('button', { name: 'Turn on' }));

    expect(
      await screen.findByRole('header', { name: 'Save your recovery codes' }),
    ).toBeOnTheScreen();
    for (const code of CODES) expect(screen.getByText(`⁦${code}⁩`)).toBeOnTheScreen();
    expect(bodyOf('post', '/me/mfa/totp')).toEqual([{ current_password: 'amber-harbor-lantern' }]);
    expect(bodyOf('post', '/me/mfa/totp/confirm')).toEqual([{ code: '123456' }]);

    await fireEvent.press(screen.getByRole('button', { name: "I've saved them" }));
    expect(await screen.findByLabelText('Status: On')).toBeOnTheScreen();
    expect(screen.queryByText(`⁦${CODES[0]}⁩`)).not.toBeOnTheScreen();
  });

  it("shows the API's answer to a wrong password on its field", async () => {
    const wrong = { field: 'current_password', code: 'incorrect', message: 'Not your password.' };
    const invalid = { status: 422, data: envelope('validation_error', 'Check.', [wrong]) };
    answerApi(mfaApi({ overrides: { 'POST /me/mfa/totp': invalid } }));
    await startApp(URL);
    await enterPassword();

    expect(await screen.findByText('Not your password.')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Turn on' })).not.toBeOnTheScreen();
  });

  it('checks the code before sending it, and shows a wrong one', async () => {
    const wrong = { field: 'code', code: 'incorrect', message: 'That code is not right.' };
    const invalid = { status: 422, data: envelope('validation_error', 'Check.', [wrong]) };
    answerApi(mfaApi({ overrides: { 'POST /me/mfa/totp/confirm': invalid } }));
    await startApp(URL);
    await enterPassword();

    await fireEvent.changeText(await screen.findByLabelText('Code, required'), '12');
    await fireEvent.press(screen.getByRole('button', { name: 'Turn on' }));
    expect(await screen.findByText('Enter the 6 digits from the app.')).toBeOnTheScreen();
    expect(sent('post', '/me/mfa/totp/confirm')).toHaveLength(0);

    await fireEvent.changeText(screen.getByLabelText('Code, required'), '654321');
    await fireEvent.press(screen.getByRole('button', { name: 'Turn on' }));
    expect(await screen.findByText('That code is not right.')).toBeOnTheScreen();
  });

  it('says to type the key when no app opens the setup', async () => {
    jest.spyOn(Linking, 'openURL').mockRejectedValue(new Error('No handler'));
    answerApi(mfaApi());
    await startApp(URL);
    await enterPassword();
    await fireEvent.press(await screen.findByRole('button', { name: 'Open in authenticator app' }));

    expect(
      await screen.findByText('No app on this device opened the setup. Enter the key by hand.'),
    ).toBeOnTheScreen();
  });

  it('explains when the role requires it', async () => {
    answerApi(mfaApi({ required: true }));
    await startApp(URL);

    expect(
      await screen.findByRole('header', { name: 'Set up two-step verification' }),
    ).toBeOnTheScreen();
  });

  it('offers to try again when the status fails to load', async () => {
    const limited = envelope('rate_limited', 'Too many requests. Try again in a minute.');
    answerApi(mfaApi({ overrides: { 'GET /me/mfa': { status: 429, data: limited } } }));
    await startApp(URL);

    expect(await screen.findByText('Too many requests. Try again in a minute.')).toBeOnTheScreen();
    answerApi(mfaApi());
    await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByLabelText('Current password, required')).toBeOnTheScreen();
  });
});

describe('two-step verification on', () => {
  it('replaces the recovery codes once confirmed, and shares them', async () => {
    const share = jest
      .spyOn(Share, 'share')
      .mockResolvedValue({ action: Share.sharedAction, activityType: undefined });
    answerDialogsWith(1);
    answerApi(mfaApi({ enabled: true }));
    await startApp(URL);

    expect(await screen.findByText('7')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Replace recovery codes' }));
    expect(
      await screen.findByRole('header', { name: 'Save your recovery codes' }),
    ).toBeOnTheScreen();
    expect(sent('post', '/me/mfa/recovery-codes')).toHaveLength(1);

    await fireEvent.press(screen.getByRole('button', { name: 'Save to…' }));
    expect(share).toHaveBeenCalledWith({ message: CODES.join('\n') });
  });

  it('turns off after confirming and a recent sign-in', async () => {
    answerDialogsWith(1);
    answerApi(mfaApi({ enabled: true }));
    await startApp(URL);
    await fireEvent.press(
      await screen.findByRole('button', { name: 'Turn off two-step verification' }),
    );

    await fireEvent.changeText(await screen.findByLabelText('Password'), 'amber-harbor-lantern');
    await fireEvent.press(screen.getByRole('button', { name: 'Confirm' }));

    expect(await screen.findByText('Two-step verification is off.')).toBeOnTheScreen();
    expect(sent('delete', '/me/mfa')).toHaveLength(2);
    expect(await screen.findByRole('button', { name: 'Continue' })).toBeOnTheScreen();
  });

  it('changes nothing when a dialog is cancelled', async () => {
    answerDialogsWith(0);
    answerApi(mfaApi({ enabled: true }));
    await startApp(URL);
    await fireEvent.press(
      await screen.findByRole('button', { name: 'Turn off two-step verification' }),
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Replace recovery codes' }));

    expect(sent('delete', '/me/mfa')).toHaveLength(0);
    expect(sent('post', '/me/mfa/recovery-codes')).toHaveLength(0);
    await waitFor(() => expect(screen.getByLabelText('Status: On')).toBeOnTheScreen());
  });
});
