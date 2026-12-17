import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';

import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { answerCrm, asked, button, choose, offered, press, sent, type } from './crmApp';
import { added, customer, lead, NOW, ok, opportunity, SARA, stage } from './crmFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers({ now: NOW });
});
afterEach(async () => {
  await settleApp();
  jest.restoreAllMocks();
});

const ONE = '/leads/l-1';
const ACTIONS = ['Qualify', 'Mark as contacted', 'Edit', 'Disqualify', 'Open again', 'Delete'];

it('the list says what is needed, and where each stands', async () => {
  answerCrm({
    'get /leads': page([lead(), lead({ id: 'l-2', subject: 'Panels', status: 'contacted' })]),
  });
  const router = await startApp('/crm/leads');
  expect(await button(/^Panels.*Contacted/)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('radio', { name: /Disqualified/ }));
  await waitFor(() => expect(asked('/leads')).toMatchObject({ status: 'disqualified' }));
  await press(/^Level meters.*Nile Irrigation/);
  await waitFor(() => expect(router.getPathname()).toBe('/crm/leads/l-1'));
});

describe('one lead', () => {
  it.each([
    ['new', ['Qualify', 'Mark as contacted', 'Edit', 'Disqualify', 'Delete']],
    ['contacted', ['Qualify', 'Edit', 'Disqualify', 'Delete']],
    ['disqualified', ['Open again', 'Delete']],
  ] as const)('%s, offers what leads on from there', async (status, names) => {
    answerCrm({ [`get ${ONE}`]: ok(lead({ status })) });
    await startApp('/crm/leads/l-1');
    expect(await button('Delete')).toBeOnTheScreen();
    expect(offered(...ACTIONS)).toEqual(names);
  });

  it('offers only what the API says the user may', async () => {
    const seen = { can_update: false, can_qualify: false, can_delete: false };
    answerCrm({ [`get ${ONE}`]: ok(lead(seen)) });
    await startApp('/crm/leads/l-1');
    expect(await screen.findByText(/LEAD-00001/)).toBeOnTheScreen();
    expect(offered(...ACTIONS)).toEqual([]);
  });

  it('is marked as contacted', async () => {
    answerCrm({ [`post ${ONE}/actions/contact`]: ok(lead({ status: 'contacted' })) });
    await startApp('/crm/leads/l-1');
    await press('Mark as contacted');
    expect(await screen.findByText('Marked as contacted')).toBeOnTheScreen();
    expect(sent('post', `${ONE}/actions/contact`)).toEqual({ version: 1 });
  });

  it('is disqualified with a reason', async () => {
    const over = lead({ status: 'disqualified', disqualified_reason: 'No budget' });
    answerCrm({ [`post ${ONE}/actions/disqualify`]: ok(over) });
    await startApp('/crm/leads/l-1');
    await press('Disqualify');
    await type(/^Reason/, 'No budget');
    const confirm = screen.getAllByRole('button', { name: 'Disqualify' }).at(-1);
    if (confirm) await fireEvent.press(confirm);
    await waitFor(() =>
      expect(sent('post', `${ONE}/actions/disqualify`)).toEqual({
        version: 1,
        reason: 'No budget',
      }),
    );
  });

  it('shows what it became', async () => {
    const became = {
      status: 'qualified' as const,
      customer: customer(),
      opportunity: { ...opportunity(), outcome: 'open' as const },
    };
    answerCrm({ [`get ${ONE}`]: ok(lead(became)) });
    const router = await startApp('/crm/leads/l-1');
    expect(await button(/^Delta Water/)).toBeOnTheScreen();
    await press(/^SCADA for Tanta/);
    await waitFor(() => expect(router.getPathname()).toBe('/crm/opportunities/o-1'));
  });
});

describe('adding one', () => {
  it('names a company, a person, or a customer', async () => {
    answerCrm({ 'post /leads': added(lead()) });
    const router = await startApp('/crm/leads/new');
    await type(/^Need/, 'Level meters');
    await press('Save');
    expect(await screen.findByText(/Name the company or the person/)).toBeOnTheScreen();
    await type('Company', 'Nile Irrigation');
    await type('Estimated value: amount', '250000');
    await press('Save');
    expect(await screen.findByText('Choose the currency of the amount.')).toBeOnTheScreen();
    await type('Estimated value: amount', '');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/crm/leads/l-1'));
    expect(sent('post', '/leads')).toMatchObject({
      subject: 'Level meters',
      company_name: 'Nile Irrigation',
      customer_id: null,
      estimated_value: null,
      currency_code: null,
    });
  });

  it('of a customer, started from its page, asks for no company', async () => {
    answerCrm({ 'post /leads': added(lead()) });
    await startApp('/crm/leads/new?customerId=c-1');
    expect(await button(/^Customer.*Delta Water/)).toBeOnTheScreen();
    expect(screen.queryByLabelText('Company')).toBeNull();
    await type(/^Need/, 'Spare parts');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', '/leads')).toHaveLength(1));
    expect(sent('post', '/leads')).toMatchObject({ customer_id: 'c-1', company_name: null });
  });
});

describe('qualifying one', () => {
  const opened = lead({
    status: 'qualified',
    opportunity: { ...opportunity(), outcome: 'open' },
  });

  it('makes an opportunity of a new customer, and opens it', async () => {
    answerCrm({ [`post ${ONE}/actions/qualify`]: ok(opened) });
    const router = await startApp('/crm/leads/l-1/qualify');
    expect(await screen.findByText(/a new customer is added: Nile Irrigation/)).toBeOnTheScreen();
    expect(screen.getByLabelText(/^Title/)).toHaveDisplayValue('Level meters for a pump station');
    await choose(/^Stage/, 'Quotation');
    await press('Qualify');
    await waitFor(() => expect(router.getPathname()).toBe('/crm/opportunities/o-1'));
    expect(sent('post', `${ONE}/actions/qualify`)).toEqual({
      version: 1,
      customer_id: null,
      title: 'Level meters for a pump station',
      stage_id: stage('Quotation').id,
      expected_close_on: null,
      allow_same_name: false,
    });
  });

  it('starts only in a stage that is open and in use', async () => {
    answerCrm();
    await startApp('/crm/leads/l-1/qualify');
    await press(/^Stage/);
    expect(await button('Quotation')).toBeOnTheScreen();
    expect(offered('New lead', 'Old stage', 'Won', 'Lost')).toEqual(['New lead']);
  });

  it('is refused where the API refuses it', async () => {
    answerCrm({ [`get ${ONE}`]: ok(lead({ can_qualify: false, owner: SARA })) });
    await startApp('/crm/leads/l-1/qualify');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
  });
});
