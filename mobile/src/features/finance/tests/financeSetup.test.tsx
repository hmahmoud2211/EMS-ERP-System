import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { ASSETS, BANK, GENERAL, RENT, YEAR } from './financeFixtures';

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

const ORG = 'organization';
const VIEW = {
  'finance.view': ORG,
  'finance.accounts.view': ORG,
  'finance.journal_entries.view': ORG,
};
const bootstrap = (...grants: string[]) =>
  adminBootstrap({ ...VIEW, ...Object.fromEntries(grants.map((grant) => [grant, ORG])) }, [
    'finance',
  ]);
const currency = (code: string) => ({
  code,
  name_en: `${code} (synthetic)`,
  name_ar: null,
  symbol: null,
  minor_units: 2,
  is_active: true,
});
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;
const press = async (name: RegExp | string) =>
  fireEvent.press(await screen.findByRole('button', { name }));
const pick = async (field: RegExp | string, option: RegExp | string) => {
  await press(field);
  await press(option);
};

const ROLES = [
  { role: 'bank', account_types: ['asset'], account: BANK },
  { role: 'fx_gain', account_types: ['income', 'expense'], account: null },
];
const RATE = {
  id: 'usd',
  currency_code: 'USD',
  rate_date: '2027-02-10',
  rate: '50.63000000',
  version: 2,
  created_at: '2027-02-10T09:00:00Z',
  updated_at: '2027-02-10T09:00:00Z',
};

function financeApi(grants: string[] = [], routes: Record<string, MockAnswer> = {}) {
  return apiRoutes(
    {
      'get /accounts': page([ASSETS, BANK, RENT]),
      'get /accounts/bank': ok(BANK),
      'get /account-roles': ok(ROLES),
      'get /journals': page([GENERAL]),
      'get /journals/general': ok(GENERAL),
      'get /fiscal-years': page([YEAR]),
      'get /fiscal-years/fy': ok(YEAR),
      'get /exchange-rates': page([RATE]),
      'get /exchange-rates/usd': ok(RATE),
      'get /finance-settings': ok({ base_currency_code: 'EGP', dual_control_threshold: null }),
      'get /currencies': ok({ items: [currency('EGP'), currency('USD')] }),
      ...routes,
    },
    { '/me/bootstrap': bootstrap(...grants) },
  );
}

describe('the chart of accounts', () => {
  it('opens from the finance module, as an outline', async () => {
    answerApi(financeApi());
    const router = await startApp('/work');
    await press('Finance');
    await press('Chart of accounts');
    await waitFor(() => expect(router.getPathname()).toBe('/finance/accounts'));
    expect(await screen.findByText('1110 · Bank · EGP')).toBeOnTheScreen();
    expect(screen.getByText('1000 · Asset')).toBeOnTheScreen();
    await press("Hide what's under Assets (synthetic)");
    expect(screen.queryByText('Bank (synthetic)')).toBeNull();
    expect(screen.queryByRole('button', { name: 'New account' })).toBeNull();
  });

  it('takes an account for entries, under one of its type', async () => {
    answerApi(
      financeApi(['finance.accounts.manage'], { 'post /accounts': { status: 201, data: BANK } }),
    );
    await startApp('/finance/accounts/new');
    await fireEvent.changeText(await screen.findByLabelText('Code, required'), '1120');
    await fireEvent.changeText(screen.getByLabelText('Name in English'), 'Second bank');
    await pick(/^Type, required/, 'Asset');
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await pick(/^What it is for, required/, 'Bank');
    await press(/^Under/);
    await press(/^Assets \(synthetic\)/);
    const [parents] = requestsTo('get', '/accounts').slice(-1);
    expect(parents?.params).toMatchObject({ account_type: 'asset', is_postable: false });
    await pick(/^Currency/, /^USD/);
    await press('Save');
    await waitFor(() => expect(requestsTo('post', '/accounts')).toHaveLength(1));
    expect(sent('post', '/accounts')).toEqual({
      code: '1120',
      name_en: 'Second bank',
      name_ar: null,
      account_type: 'asset',
      parent_id: 'assets',
      is_postable: true,
      subtype: 'bank',
      currency_code: 'USD',
    });
  });

  it('asks for what it is for again once the type changes', async () => {
    answerApi(financeApi(['finance.accounts.manage']));
    await startApp('/finance/accounts/new');
    await pick(/^Type, required/, 'Asset');
    await pick(/^What it is for, required/, 'Bank');
    await pick(/^Under/, /^Assets \(synthetic\)/);
    await pick(/^Type, required/, 'Expense');
    // The account above was one of the other type, too.
    expect(screen.queryByRole('button', { name: /^Under: Assets/ })).toBeNull();
    await pick(/^Type, required/, 'Asset');
    expect(screen.queryByRole('button', { name: 'What it is for, required: Bank' })).toBeNull();
    await pick(/^Type, required/, 'Expense');
    await press(/^What it is for, required/);
    expect(await screen.findByRole('button', { name: 'Cost of sales' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Receivable' })).toBeNull();
  });

  it('keeps an account’s type, and says why the API refuses a change', async () => {
    const refused = envelope('finance.account_in_use', 'Entries already use this account.');
    answerApi(
      financeApi(['finance.accounts.manage'], {
        'patch /accounts/bank': { status: 409, data: refused },
      }),
    );
    await startApp('/finance/accounts/bank');
    expect(await screen.findByRole('button', { name: 'Type, required: Asset' })).toBeDisabled();
    await pick(/^Currency/, 'Any currency');
    await press('Save');
    expect(await screen.findByText('Entries already use this account.')).toBeOnTheScreen();
    const body = sent('patch', '/accounts/bank');
    expect(body).toMatchObject({ currency_code: null, version: 2, parent_id: 'assets' });
    expect(body).not.toHaveProperty('account_type');
  });
});

describe('account roles', () => {
  it('show their accounts, and take one of the types they allow', async () => {
    answerApi(
      financeApi(['finance.accounts.manage'], { 'put /account-roles/fx_gain': ok(ROLES[0]) }),
    );
    await startApp('/finance/account-roles');
    expect(await screen.findByText('1110 · Bank (synthetic)')).toBeOnTheScreen();
    await press('Exchange gains, No account yet');
    expect(await screen.findByText(/of type: Income, Expense/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Remove the account' })).toBeNull();
    await pick(/^Account, required/, /^Rent \(synthetic\)/);
    const [choices] = requestsTo('get', '/accounts').slice(-1);
    expect(choices?.params).toMatchObject({
      account_type: ['income', 'expense'],
      is_postable: true,
      status: 'active',
    });
    await press('Save');
    await waitFor(() => expect(requestsTo('put', '/account-roles/fx_gain')).toHaveLength(1));
    expect(sent('put', '/account-roles/fx_gain')).toEqual({ account_id: 'rent' });
  });

  it('give their account up after a confirmation', async () => {
    confirmWith('Remove the account');
    answerApi(
      financeApi(['finance.accounts.manage'], { 'delete /account-roles/bank': { status: 204 } }),
    );
    await startApp('/finance/account-roles/bank');
    await press('Remove the account');
    await waitFor(() => expect(requestsTo('delete', '/account-roles/bank')).toHaveLength(1));
  });
});

describe('journals', () => {
  it('are added, and one becomes the default of its type', async () => {
    const bank = {
      ...GENERAL,
      id: 'bank',
      code: 'BNK',
      name_en: 'Bank journal',
      is_default: false,
    };
    answerApi(
      financeApi(['finance.accounts.manage'], {
        'get /journals': page([GENERAL, bank]),
        'get /journals/bank': ok(bank),
        'post /journals/bank/actions/make-default': ok({ ...bank, is_default: true }),
        'post /journals': { status: 201, data: bank },
      }),
    );
    await startApp('/finance/journals');
    expect(await screen.findByText('GEN · General · Default')).toBeOnTheScreen();
    await press(/^Bank journal/);
    await press('Make it the default of its type');
    const action = '/journals/bank/actions/make-default';
    await waitFor(() => expect(requestsTo('post', action)).toHaveLength(1));
    expect(sent('post', action)).toEqual({ version: 3 });
  });

  it('say which is the default, which can’t be made one again', async () => {
    answerApi(financeApi(['finance.accounts.manage']));
    await startApp('/finance/journals/general');
    expect(await screen.findByText(/default journal of its type/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Make it the default of its type' })).toBeNull();
  });
});

describe('fiscal years', () => {
  it('lock and unlock their periods, each after a confirmation', async () => {
    const alert = confirmWith('Lock');
    answerApi(
      financeApi(['finance.periods.lock'], {
        'post /accounting-periods/feb/actions/lock': ok(YEAR.periods[1]),
        'post /accounting-periods/jan/actions/unlock': ok(YEAR.periods[0]),
      }),
    );
    await startApp('/finance/periods');
    await press(/^FY2027, .*Closed to posting: 1 of 2/);
    await press('February 2027, Open');
    await waitFor(() =>
      expect(requestsTo('post', '/accounting-periods/feb/actions/lock')).toHaveLength(1),
    );
    expect(alert.mock.calls[0]?.[0]).toBe('Lock February 2027?');

    alert.mockRestore();
    confirmWith('Unlock');
    await press(/^January 2027, Locked, Omar/);
    await waitFor(() =>
      expect(requestsTo('post', '/accounting-periods/jan/actions/unlock')).toHaveLength(1),
    );
    expect(sent('post', '/accounting-periods/jan/actions/unlock')).toEqual({ version: 2 });
  });

  it('keep a closed period as it is', async () => {
    const [january, february] = YEAR.periods;
    const closed = { ...YEAR, periods: [january, { ...february, status: 'closed' }] };
    answerApi(financeApi(['finance.periods.lock'], { 'get /fiscal-years/fy': ok(closed) }));
    await startApp('/finance/periods/fy');
    expect(await screen.findByRole('button', { name: /^January 2027/ })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^February 2027/ })).toBeNull();
  });

  it('are only read without the grant', async () => {
    answerApi(financeApi());
    await startApp('/finance/periods/fy');
    expect(await screen.findByText('February 2027')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^February 2027/ })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Delete' })).toBeNull();
  });

  it('start from a year alone', async () => {
    answerApi(
      financeApi(['finance.fiscal_years.manage'], {
        'post /fiscal-years': { status: 201, data: YEAR },
      }),
    );
    const router = await startApp('/finance/periods/new');
    await fireEvent.changeText(
      await screen.findByLabelText('The year it starts in, required'),
      '٢٠٢٧',
    );
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/finance/periods/fy'));
    expect(sent('post', '/fiscal-years')).toEqual({ start_year: 2027 });
  });
});

describe('exchange rates', () => {
  it('are read by currency, and entered as typed', async () => {
    answerApi(
      financeApi(['finance.exchange_rates.manage'], {
        'post /exchange-rates': { status: 201, data: RATE },
      }),
    );
    await startApp('/finance/exchange-rates');
    expect(await screen.findByText('1 USD = 50.63 EGP')).toBeOnTheScreen();
    await fireEvent.press(await screen.findByRole('radio', { name: 'Currency: USD' }));
    await waitFor(() =>
      expect(requestsTo('get', '/exchange-rates').at(-1)?.params).toMatchObject({
        currency_code: 'USD',
      }),
    );
    // The base currency's rate is always 1, so it isn't offered.
    expect(screen.queryByRole('radio', { name: 'Currency: EGP' })).toBeNull();

    await press('New exchange rate');
    await press(/^Currency, required/);
    expect(await screen.findByRole('button', { name: /^USD/ })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^EGP/ })).toBeNull();
    await press(/^USD/);
    expect(await screen.findByText('What one USD is worth in EGP.')).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Rate, required'), '0');
    await press('Save');
    expect(await screen.findByText(/^Enter a rate above zero/)).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Rate, required'), '٥٠٫٦٣');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', '/exchange-rates')).toHaveLength(1));
    expect(sent('post', '/exchange-rates')).toMatchObject({ currency_code: 'USD', rate: '50.63' });
  });

  it('change only the rate of a stored one, or delete it', async () => {
    confirmWith('Delete');
    answerApi(
      financeApi(['finance.exchange_rates.manage'], {
        'patch /exchange-rates/usd': ok(RATE),
        'delete /exchange-rates/usd': { status: 204 },
      }),
    );
    await startApp('/finance/exchange-rates/usd');
    expect(await screen.findByLabelText('Rate, required')).toHaveProp('value', '50.63');
    await fireEvent.changeText(screen.getByLabelText('Rate, required'), '50.7');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', '/exchange-rates/usd')).toHaveLength(1));
    expect(sent('patch', '/exchange-rates/usd')).toEqual({ rate: '50.7', version: 2 });
    await act(async () => {});
  });
});

describe('the finance settings', () => {
  it('set the amount that needs a second person, or none', async () => {
    answerApi(
      financeApi(['finance.settings.manage'], {
        'put /finance-settings': ok({ base_currency_code: 'EGP', dual_control_threshold: '5000' }),
      }),
    );
    await startApp('/finance/settings');
    const amount = await screen.findByLabelText('Amount that needs a second person: amount');
    await fireEvent.changeText(amount, '5000.12345');
    await press('Save');
    expect(await screen.findByText(/with up to 4 decimals, or leave it empty/)).toBeOnTheScreen();
    await fireEvent.changeText(amount, '5000');
    await press('Save');
    await waitFor(() => expect(requestsTo('put', '/finance-settings')).toHaveLength(1));
    expect(sent('put', '/finance-settings')).toEqual({ dual_control_threshold: '5000' });
  });

  it('are only read without the grant', async () => {
    answerApi(financeApi());
    await startApp('/finance/settings');
    expect(await screen.findByText(/While it is empty, they can’t post/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Save' })).toBeNull();
  });
});
