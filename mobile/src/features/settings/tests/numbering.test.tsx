import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { adminBootstrap } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert } from 'react-native';

import type { Schema } from '@/api';
import { isolateLtr } from '@/localization';
import { saveSession } from '@/storage/sessionStorage';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(async () => {
  jest.restoreAllMocks();
  await settleApp();
});
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const MANAGER = adminBootstrap(
  { 'settings.view': 'organization', 'settings.sequences.manage': 'organization' },
  ['settings'],
);
const READER = adminBootstrap({ 'settings.view': 'organization' }, ['settings']);
const CURRENCIES = adminBootstrap({ 'settings.currencies.manage': 'organization' }, ['settings']);

const REQUESTS: Schema<'DocumentSequenceRead'> = {
  document_type: 'approvals.generic_request',
  module_id: 'approvals',
  gapless: false,
  by_series: false,
  customized: false,
  prefix: 'REQ-{YYYY}-',
  padding: 4,
  reset_policy: 'yearly',
  period: '2026',
  next_number: 12,
  preview: 'REQ-2026-0012',
  series: [],
};
const JOURNALS: Schema<'DocumentSequenceRead'> = {
  ...REQUESTS,
  document_type: 'finance.journal_entry',
  module_id: 'finance',
  gapless: true,
  by_series: true,
  customized: true,
  prefix: '{SERIES}-{FY}-',
  reset_policy: 'fiscal_year',
  next_number: null,
  preview: '{SERIES}-2026-0001',
  series: [{ series: 'GEN', next_number: 8, preview: 'GEN-2026-0008' }],
};
const FUTURE = { ...REQUESTS, document_type: 'sales.quotation', preview: 'QUO-0001' };
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;
const url = (type: string) => `/document-sequences/${type}`;

function numbering(bootstrap = MANAGER, routes: Record<string, MockAnswer | MockHandler> = {}) {
  return apiRoutes(
    {
      'get /document-sequences': ok([REQUESTS, JOURNALS, FUTURE]),
      [`get ${url('approvals.generic_request')}`]: ok(REQUESTS),
      [`get ${url('finance.journal_entry')}`]: ok(JOURNALS),
      [`put ${url('approvals.generic_request')}`]: ok({ ...REQUESTS, preview: 'R-26-00012' }),
      [`post ${url('finance.journal_entry')}/actions/set-next-number`]: ok(JOURNALS),
      ...routes,
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('document numbering', () => {
  it('lists each kind with its next number, and opens one', async () => {
    answerApi(numbering(READER));
    const router = await startApp('/admin/settings/sequences');

    expect(
      await screen.findByRole('button', {
        name: `Requests, Next: ${isolateLtr('REQ-2026-0012')}`,
      }),
    ).toBeOnTheScreen();
    // In Arabic its braces and digits would change places.
    expect(screen.getByText(`Like ${isolateLtr('{SERIES}-2026-0001')}`)).toBeOnTheScreen();
    // A kind the app doesn't know yet shows its code.
    expect(screen.getByText('sales.quotation')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: /^Journal entries/ }));
    await waitFor(() =>
      expect(router.getPathname()).toBe('/admin/settings/sequences/finance.journal_entry'),
    );
    expect(await screen.findByText(/GEN-2026-0008/)).toBeOnTheScreen();
    expect(screen.getByText('Every fiscal year')).toBeOnTheScreen();
    expect(screen.getByText('These numbers never skip one.')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Edit format' })).toBeNull();
  });

  it('changes a format, and says what numbers look like now', async () => {
    answerApi(numbering());
    await startApp('/admin/settings/sequences/approvals.generic_request');
    await fireEvent.press(await screen.findByRole('button', { name: 'Edit format' }));
    const prefix = await screen.findByLabelText('Prefix');
    expect(prefix).toHaveProp('value', 'REQ-{YYYY}-');
    expect(screen.getByText(/Use \{YYYY\} or \{YY\} for the year/)).toBeOnTheScreen();
    await fireEvent.changeText(prefix, 'R-{YY}-');
    await fireEvent.changeText(screen.getByLabelText('Digits, required'), '٥');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Saved. Numbers now look like R-26-00012')).toBeOnTheScreen();
    expect(sent('put', url('approvals.generic_request'))).toEqual({
      prefix: 'R-{YY}-',
      padding: 5,
      reset_policy: 'yearly',
    });
  });

  it('shows why the API refuses a format', async () => {
    const refused = envelope(
      'settings.sequence_reset_locked',
      'Numbers were already issued, so their restart cannot change.',
    );
    answerApi(
      numbering(MANAGER, {
        [`put ${url('approvals.generic_request')}`]: { status: 409, data: refused },
      }),
    );
    await startApp('/admin/settings/sequences/approvals.generic_request/edit');
    await fireEvent.press(
      await screen.findByRole('button', {
        name: 'Starts again at 1, required: Every calendar year',
      }),
    );
    await fireEvent.press(await screen.findByRole('button', { name: 'Never' }));
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(
      await screen.findByText('Numbers were already issued, so their restart cannot change.'),
    ).toBeOnTheScreen();
  });

  it('sets the next number of a series', async () => {
    answerApi(numbering());
    await startApp('/admin/settings/sequences/finance.journal_entry/next-number');
    await fireEvent.press(await screen.findByRole('button', { name: 'Save' }));
    expect(await screen.findAllByText(/Fill in this field|Enter a whole number/)).not.toHaveLength(
      0,
    );

    await fireEvent.changeText(screen.getByLabelText('Series, required'), 'BNK');
    await fireEvent.changeText(screen.getByLabelText('New next number, required'), '501');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    const action = `${url('finance.journal_entry')}/actions/set-next-number`;
    await waitFor(() => expect(requestsTo('post', action)).toHaveLength(1));
    expect(sent('post', action)).toEqual({ series: 'BNK', next_number: 501 });
  });
});

describe('currencies', () => {
  const EGP = {
    code: 'EGP',
    name_en: 'Egyptian Pound',
    name_ar: 'جنيه مصري',
    symbol: 'E£',
    minor_units: 2,
    is_active: true,
  };
  const KWD = {
    ...EGP,
    code: 'KWD',
    name_en: 'Kuwaiti Dinar',
    name_ar: 'دينار كويتي',
    minor_units: 3,
    is_active: false,
  };

  function currencies(routes: Record<string, MockAnswer> = {}) {
    return apiRoutes(
      {
        'get /currencies': ok({ items: [EGP, KWD] }),
        'post /currencies/KWD/actions/activate': ok({ ...KWD, is_active: true }),
        'post /currencies/EGP/actions/deactivate': {
          status: 409,
          data: envelope('settings.base_currency', 'An organization keeps its books in it.'),
        },
        ...routes,
      },
      { '/me/bootstrap': CURRENCIES },
    );
  }

  it('open from the settings for their own grant, and are found on the device', async () => {
    answerApi(currencies());
    await startApp('/admin/settings');
    expect(screen.queryByRole('button', { name: 'Modules' })).toBeNull();
    await fireEvent.press(await screen.findByRole('button', { name: 'Currencies' }));

    expect(await screen.findByRole('switch', { name: 'Egyptian Pound' })).toBeOnTheScreen();
    expect(screen.getByHintText('KWD · Decimal places: 3')).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Search currencies'), 'دينار');
    await act(async () => jest.advanceTimersByTime(300));
    expect(screen.queryByRole('switch', { name: 'Egyptian Pound' })).toBeNull();
    await fireEvent(
      screen.getByRole('switch', { name: 'Only the ones in use' }),
      'valueChange',
      true,
    );
    expect(screen.queryByRole('switch', { name: 'Kuwaiti Dinar' })).toBeNull();
    expect(requestsTo('get', '/currencies')).toHaveLength(1);
  });

  it('switch on at once, and off once confirmed', async () => {
    confirmWith('Switch off');
    answerApi(currencies());
    await startApp('/admin/settings/currencies');
    await fireEvent(
      await screen.findByRole('switch', { name: 'Kuwaiti Dinar' }),
      'valueChange',
      true,
    );
    expect(await screen.findByText('Kuwaiti Dinar is on')).toBeOnTheScreen();
    expect(Alert.alert).not.toHaveBeenCalled();

    await fireEvent(screen.getByRole('switch', { name: 'Egyptian Pound' }), 'valueChange', false);
    expect(await screen.findByText('An organization keeps its books in it.')).toBeOnTheScreen();
  });
});
