import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { BANK, DRAFT, GENERAL, POSTED, RENT } from './financeFixtures';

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

const CREATE = 'finance.journal_entries.create';
const POST = 'finance.journal_entries.post';
const REVERSE = 'finance.journal_entries.reverse';
const settings = (threshold: string | null) =>
  ok({ base_currency_code: 'EGP', dual_control_threshold: threshold });
// Somebody else's draft: the signed-in user may post it.
const OTHERS = { ...DRAFT, prepared_by: { id: 'u9', display_name: 'Laila (synthetic)' } };

function entriesApi(grants: string[] = [], routes: Record<string, MockAnswer> = {}) {
  return apiRoutes(
    {
      'get /journal-entries': page([DRAFT, POSTED]),
      'get /journal-entries/e1': ok(DRAFT),
      'get /journal-entries/e2': ok(POSTED),
      'get /accounts': page([BANK, RENT]),
      'get /journals': page([GENERAL]),
      'get /finance-settings': settings(null),
      'get /currencies': ok({ items: [currency('EGP'), currency('USD')] }),
      ...routes,
    },
    { '/me/bootstrap': bootstrap(...grants) },
  );
}

it.each(['', '/accounts', '/settings', '/periods/fy', '/journal-entries', '/journal-entries/new'])(
  'refuses /finance%s without its grant, and asks the API for nothing',
  async (path) => {
    answerApi(apiRoutes({}, { '/me/bootstrap': adminBootstrap({}, ['finance']) }));
    await startApp(`/finance${path}`);
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', path || '/accounts')).toHaveLength(0);
  },
);

describe('journal entries', () => {
  it('are listed by status, and open with their lines at the day’s rate', async () => {
    answerApi(entriesApi());
    const router = await startApp('/finance/journal-entries');
    expect(await screen.findByText(/^GEN · /)).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('radio', { name: 'Status: Posted' }));
    await waitFor(() =>
      expect(requestsTo('get', '/journal-entries').at(-1)?.params).toMatchObject({
        status: 'posted',
      }),
    );
    await press(/^February rent, GEN-2027-00001 .*EGP 5,063\.00, Posted$/);
    await waitFor(() => expect(router.getPathname()).toBe('/finance/journal-entries/e2'));
    expect(
      await screen.findByLabelText(
        /^Rent \(synthetic\), .*Debit USD 100\.00, at 50\.63: EGP 5,063\.00$/,
      ),
    ).toBeOnTheScreen();
    expect(screen.getByText('Omar (synthetic)')).toBeOnTheScreen();
    expect(screen.getByText('Entered by hand')).toBeOnTheScreen();
    // In two currencies the sides needn't match: only their worth does.
    expect(screen.queryByText(/Difference/)).toBeNull();
    // Nothing changes a posted entry.
    for (const name of ['Post', 'Edit', 'Delete', 'Reverse']) {
      expect(screen.queryByRole('button', { name })).toBeNull();
    }
  });

  it('show what a credit in another currency is worth, as the API sends both sides', async () => {
    const [debit, credit] = POSTED.lines;
    const paid = {
      ...POSTED,
      lines: [
        { ...debit, line_no: 1, account: BANK, debit: null, credit: '100.0000' },
        { ...credit, line_no: 2, account: RENT, debit: '5063.0000', credit: null },
      ].map((line) => ({ ...line, base_debit: line.base_credit, base_credit: line.base_debit })),
    };
    answerApi(entriesApi([], { 'get /journal-entries/e2': ok(paid) }));
    await startApp('/finance/journal-entries/e2');
    expect(
      await screen.findByLabelText(
        /^Bank \(synthetic\), .*Credit USD 100\.00, at 50\.63: EGP 5,063\.00$/,
      ),
    ).toBeOnTheScreen();
    expect(screen.getByLabelText(/^Rent \(synthetic\), .*Debit EGP 5,063\.00$/)).toBeOnTheScreen();
  });

  it('are written line by line, with the sides added up', async () => {
    answerApi(entriesApi([CREATE], { 'post /journal-entries': { status: 201, data: DRAFT } }));
    const router = await startApp('/finance/journal-entries/new');
    await press('Save');
    expect(await screen.findByText('Add at least one line.')).toBeOnTheScreen();
    await pick(/^Journal, required/, /^General \(synthetic\)/);
    await fireEvent.changeText(screen.getByLabelText('Description, required'), 'February rent');

    await press('Add a line');
    await pick(/^Account, required/, /^Rent \(synthetic\)/);
    await fireEvent.changeText(await screen.findByLabelText('Amount, required: amount'), '1500.50');
    await press('Done');
    expect(
      await screen.findByRole('button', { name: 'Rent (synthetic), Debit EGP 1,500.50' }),
    ).toBeOnTheScreen();
    expect(screen.getByText('Difference')).toBeOnTheScreen();
    expect(screen.getAllByText('EGP 1,500.50')).toHaveLength(3);

    await press('Add a line');
    await pick(/^Account, required/, /^Bank \(synthetic\)/);
    await fireEvent.press(await screen.findByRole('radio', { name: 'Credit' }));
    await fireEvent.changeText(screen.getByLabelText('Amount, required: amount'), '1500.5');
    await waitFor(() => expect(screen.queryByText(/Difference/)).toBeNull());
    await press('Save');

    await waitFor(() => expect(router.getPathname()).toBe('/finance/journal-entries/e1'));
    const [request] = requestsTo('post', '/journal-entries');
    expect(request?.headers?.['Idempotency-Key']).toBeTruthy();
    const nothing = { analytic_account_id: null, cost_center_id: null, finance_partner_id: null };
    expect(sent('post', '/journal-entries')).toMatchObject({
      journal_id: 'general',
      entry_date: expect.stringMatching(/^\d{4}-\d{2}-\d{2}$/) as string,
      description: 'February rent',
      lines: [
        { ...nothing, account_id: 'rent', debit: '1500.50', credit: null, currency_code: 'EGP' },
        { ...nothing, account_id: 'bank', debit: null, credit: '1500.5', currency_code: 'EGP' },
      ],
    });
  });

  it('count a line by its cost center, which can be taken off again', async () => {
    const PUMPS = { id: 'cc', code: 'PUMPS', name_en: 'Pumps (synthetic)', name_ar: null };
    // What the form doesn't show is sent back as it was.
    const analytic_account = { ...PUMPS, id: 'station' };
    const counted = {
      ...DRAFT,
      lines: [{ ...DRAFT.lines[0], cost_center: PUMPS, analytic_account }],
    };
    answerApi(
      entriesApi([CREATE, 'organizations.view'], {
        'get /journal-entries/e1': ok(counted),
        'get /cost-centers': page([{ ...PUMPS, status: 'active' }]),
        'patch /journal-entries/e1': ok(counted),
      }),
    );
    await startApp('/finance/journal-entries/e1/edit');
    await press(/^Rent \(synthetic\), Debit/);
    await press('Cost center: Pumps (synthetic)');
    await press('None');
    await press('Done');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', '/journal-entries/e1')).toHaveLength(1));
    expect(sent('patch', '/journal-entries/e1')).toMatchObject({
      lines: [
        {
          account_id: 'rent',
          cost_center_id: null,
          analytic_account_id: 'station',
          debit: '1500',
        },
      ],
    });
  });

  it('offer no cost center to someone who can’t read them', async () => {
    answerApi(entriesApi([CREATE]));
    await startApp('/finance/journal-entries/e1/edit');
    await press(/^Rent \(synthetic\), Debit/);
    expect(await screen.findByLabelText('Note on this line')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Cost center/ })).toBeNull();
    expect(requestsTo('get', '/cost-centers')).toHaveLength(0);
  });

  it('start a line in the currency of the last one, and close when one is removed', async () => {
    const [first] = POSTED.lines;
    const draft = { ...DRAFT, lines: [DRAFT.lines[1], first] };
    answerApi(entriesApi([CREATE], { 'get /journal-entries/e1': ok(draft) }));
    await startApp('/finance/journal-entries/e1/edit');
    await press('Add a line');
    const amount = () => screen.queryByLabelText('Amount, required: amount');
    await waitFor(() => expect(amount()).toBeOnTheScreen());
    expect(screen.getByRole('button', { name: /^Amount.*currency: USD/ })).toBeOnTheScreen();
    await press(/^Bank \(synthetic\), Credit/);
    await press('Remove this line');
    // The line that took its place stays closed.
    await waitFor(() => expect(amount()).toBeNull());
    expect(screen.getByRole('button', { name: /^Rent \(synthetic\), Debit/ })).toBeOnTheScreen();
  });

  it('mark the line that is incomplete, or that the API refuses', async () => {
    const refused = envelope('validation_error', 'Check the fields.', [
      { field: 'lines.1.currency_code', code: 'invalid_choice', message: 'It takes only EGP.' },
    ]);
    answerApi(
      entriesApi([CREATE], { 'patch /journal-entries/e1': { status: 422, data: refused } }),
    );
    await startApp('/finance/journal-entries/e1/edit');
    await press(/^Rent \(synthetic\), Debit/);
    await fireEvent.changeText(await screen.findByLabelText('Amount, required: amount'), '0');
    await press('Done');
    await press('Save');
    await press(/^Rent \(synthetic\), .*Incomplete$/);
    expect(await screen.findByText(/^Enter an amount above zero/)).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Amount, required: amount'), '1500');
    await press('Done');
    await press('Save');

    await press(/^Bank \(synthetic\), .*Incomplete$/);
    expect(await screen.findByText('It takes only EGP.')).toBeOnTheScreen();
    expect(sent('patch', '/journal-entries/e1')).toMatchObject({ version: 5 });
  });

  it('are posted once confirmed, by somebody who didn’t prepare them', async () => {
    const alert = confirmWith('Post');
    answerApi(
      entriesApi([POST], {
        'get /journal-entries/e1': ok(OTHERS),
        'post /journal-entries/e1/actions/post': ok(POSTED),
      }),
    );
    await startApp('/finance/journal-entries/e1');
    await press('Post');
    const action = '/journal-entries/e1/actions/post';
    await waitFor(() => expect(requestsTo('post', action)).toHaveLength(1));
    expect(sent('post', action)).toEqual({ version: 5 });
    expect(requestsTo('post', action)[0]?.headers?.['Idempotency-Key']).toBeTruthy();
    expect(alert.mock.calls[0]?.[1]).toMatch(/can only be reversed, not changed/);
  });

  it('say so when somebody else must post them', async () => {
    answerApi(entriesApi([POST, CREATE]));
    await startApp('/finance/journal-entries/e1');
    expect(await screen.findByText('Somebody else must post this entry')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Post' })).toBeNull();
    expect(screen.getByRole('button', { name: 'Edit' })).toBeOnTheScreen();
  });

  it('leave it to the API once there is an amount, and show its reason', async () => {
    confirmWith('Post');
    const refused = envelope('finance.unbalanced_entry', 'The entry doesn’t balance.', [
      { field: 'lines', code: 'out_of_range', message: 'Debits are 10 EGP and credits are 9 EGP.' },
    ]);
    answerApi(
      entriesApi([POST], {
        'get /finance-settings': settings('10000.0000'),
        'post /journal-entries/e1/actions/post': { status: 422, data: refused },
      }),
    );
    await startApp('/finance/journal-entries/e1');
    await press('Post');
    expect(await screen.findByText(/Debits are 10 EGP and credits are 9 EGP\./)).toBeOnTheScreen();
  });

  it('are deleted only as drafts', async () => {
    confirmWith('Delete');
    answerApi(entriesApi([CREATE], { 'delete /journal-entries/e1': { status: 204 } }));
    const router = await startApp('/finance/journal-entries');
    await press(/^February rent, GEN · .*Draft$/);
    await press('Delete');
    await waitFor(() => expect(requestsTo('delete', '/journal-entries/e1')).toHaveLength(1));
    await waitFor(() => expect(router.getPathname()).toBe('/finance/journal-entries'));
  });

  it('are undone by another entry, which opens', async () => {
    const reversal = {
      ...POSTED,
      id: 'e3',
      number: 'GEN-2027-00002',
      posting_kind: 'reversal',
      reversal_of: { id: 'e2', number: POSTED.number, entry_date: POSTED.entry_date },
    };
    answerApi(
      entriesApi([REVERSE], {
        'post /journal-entries/e2/actions/reverse': ok(reversal),
        'get /journal-entries/e3': ok(reversal),
      }),
    );
    const router = await startApp('/finance/journal-entries/e2');
    await press('Reverse');
    expect(await screen.findByText(/undoes GEN-2027-00001/)).toBeOnTheScreen();
    // It posts an entry at once, so the button says what it does.
    expect(screen.queryByRole('button', { name: 'Save' })).toBeNull();
    await press('Reverse');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Reason, required'), 'Wrong month');
    await press('Reverse');

    await waitFor(() => expect(router.getPathname()).toBe('/finance/journal-entries/e3'));
    const action = '/journal-entries/e2/actions/reverse';
    expect(sent('post', action)).toEqual({
      reason: 'Wrong month',
      reversal_date: null,
      version: 5,
    });
    expect(requestsTo('post', action)[0]?.headers?.['Idempotency-Key']).toBeTruthy();
    // A reversal isn't itself reversed.
    expect(
      await screen.findByRole('button', { name: 'Open the entry it reverses: GEN-2027-00001' }),
    ).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Reverse' })).toBeNull();
  });

  it('that another module’s document made are corrected there', async () => {
    const invoice = { ...POSTED, source_type: 'finance.invoice', posting_kind: 'sales.invoice' };
    answerApi(entriesApi([REVERSE], { 'get /journal-entries/e2': ok(invoice) }));
    await startApp('/finance/journal-entries/e2');
    expect(await screen.findByText('sales.invoice')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Reverse' })).toBeNull();
  });
});
