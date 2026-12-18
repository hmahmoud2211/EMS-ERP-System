import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import type { MockAnswer, MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen } from 'expo-router/testing-library';

import type { Schema } from '@/api';
import { saveSession } from '@/storage/sessionStorage';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const POLICY: Schema<'PasswordPolicyRead'> = {
  min_length: 12,
  require_upper: true,
  require_lower: true,
  require_digit: true,
  require_symbol: false,
  max_age_days: null,
  history_count: 5,
  lockout_threshold: 10,
  lockout_minutes: 15,
  mfa_required: false,
  customized: false,
};

const echo =
  <Read extends object>(record: Read): MockHandler =>
  (config) =>
    ({ status: 200, data: { ...record, ...JSON.parse(String(config.data)) } }) as MockAnswer;

const sent = (url: string) => JSON.parse(String(requestsTo('put', url)[0]?.data));

function formsApi(permissions: Record<string, string>, policy = POLICY) {
  return apiRoutes(
    {
      'get /password-policy': { status: 200, data: policy },
      'put /password-policy': echo({ ...POLICY, customized: true }),
      'get /branding': {
        status: 200,
        data: { primary_color: null, secondary_color: null, logo_file_id: null },
      },
      'put /branding': echo({}),
    },
    { '/me/bootstrap': adminBootstrap({ 'settings.view': 'organization', ...permissions }) },
  );
}

describe('the password policy', () => {
  it('checks the ranges, then saves the whole policy', async () => {
    answerApi(formsApi({ 'settings.password_policy.manage': 'organization' }));
    await startApp('/admin/settings/password-policy');

    expect(await screen.findByText('This organization uses the default policy')).toBeOnTheScreen();
    const shortest = screen.getByLabelText('Shortest password, required');
    expect(shortest).toHaveDisplayValue('12');
    await fireEvent.changeText(shortest, '8');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('Enter a whole number from 10 to 128.')).toBeOnTheScreen();
    expect(requestsTo('put', '/password-policy')).toHaveLength(0);

    await fireEvent.changeText(shortest, '14');
    // An Arabic keyboard types Arabic-Indic digits.
    await fireEvent.changeText(screen.getByLabelText('Days before a password expires'), '٩٠');
    await fireEvent(
      screen.getByRole('switch', { name: 'Two-step verification for everyone' }),
      'valueChange',
      true,
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Password policy saved')).toBeOnTheScreen();
    const { customized: _, ...unchanged } = POLICY;
    expect(sent('/password-policy')).toEqual({
      ...unchanged,
      min_length: 14,
      max_age_days: 90,
      mfa_required: true,
    });
  });

  it('sends no expiry when the days are left empty', async () => {
    const manage = { 'settings.password_policy.manage': 'organization' };
    answerApi(formsApi(manage, { ...POLICY, max_age_days: 90, customized: true }));
    await startApp('/admin/settings/password-policy');
    const days = await screen.findByLabelText('Days before a password expires');
    expect(days).toHaveDisplayValue('90');
    await fireEvent.changeText(days, ' ');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Password policy saved')).toBeOnTheScreen();
    expect(sent('/password-policy')).toMatchObject({ max_age_days: null });
  });

  it('shows the policy to a reader without Save', async () => {
    answerApi(formsApi({}));
    await startApp('/admin/settings/password-policy');

    expect(await screen.findByLabelText('Shortest password, required')).not.toBeEnabled();
    expect(screen.getByRole('switch', { name: 'Must contain a digit' })).toBeDisabled();
    expect(screen.queryByRole('button', { name: 'Save' })).not.toBeOnTheScreen();
  });
});

describe('branding', () => {
  it('previews the colours, says which would not read, and saves them', async () => {
    answerApi(formsApi({ 'settings.branding.manage': 'organization' }));
    await startApp('/admin/settings/branding');

    const main = await screen.findByLabelText('Main colour');
    await fireEvent.changeText(main, 'blue');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(
      await screen.findByText('Enter a colour as # and six hexadecimal digits, such as #0B5FFF.'),
    ).toBeOnTheScreen();

    // Yellow can't be read on the light surfaces; the dark appearance keeps it.
    await fireEvent.changeText(main, '#ffeb3b');
    expect(
      await screen.findByText(
        'Main colour is too hard to read in the light appearance, so the app keeps its own colour there.',
      ),
    ).toBeOnTheScreen();
    expect(screen.getByText('Light appearance')).toBeOnTheScreen();
    expect(screen.getByText('Dark appearance')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Branding saved')).toBeOnTheScreen();
    expect(sent('/branding')).toEqual({ primary_color: '#FFEB3B', secondary_color: null });
  });
});
