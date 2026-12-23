import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { answerSales, asked, button, offered, press, sent } from './salesApp';
import { ENGINEER, listed, MANAGER, NOW, ok, quotation } from './salesFixtures';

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

const ONE = '/quotations/q-1';
const ACTIONS = [
  'Change the terms',
  'Send for approval',
  'Record as sent',
  'Record as accepted',
  'Record as declined',
  'New revision',
  'Revisions',
  'Delete',
];

describe('the list', () => {
  it('shows each with its customer, total, and revision, and opens one', async () => {
    answerSales({
      'get /quotations': page([
        listed(),
        listed({ id: 'q-2', number: 'QUO-00002', title: 'Metering', revision_no: 2 }),
      ]),
    });
    const router = await startApp('/sales');
    expect(await button(/^Metering.*QUO-00002.*Delta Water.*Revision 2/)).toBeOnTheScreen();
    await press(/^Pumping station panels/);
    await waitFor(() => expect(router.getPathname()).toBe('/sales/q-1'));
  });

  it('shows what is being prepared, or what was answered', async () => {
    answerSales();
    await startApp('/sales');
    await fireEvent.press(await screen.findByRole('radio', { name: /Being prepared/ }));
    await waitFor(() =>
      expect(asked('/quotations')).toMatchObject({ status: ['draft', 'returned'] }),
    );
    await fireEvent.press(screen.getByRole('radio', { name: /Answered or expired/ }));
    await waitFor(() =>
      expect(asked('/quotations')).toMatchObject({ status: ['accepted', 'declined', 'expired'] }),
    );
  });

  it('offers no "Mine" to whoever sees only their own, and no new one without the grant', async () => {
    answerSales({}, { 'sales.view': 'own' });
    await startApp('/sales');
    expect(await button(/^Pumping station panels/)).toBeOnTheScreen();
    expect(screen.queryByRole('radio', { name: /^Mine/ })).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'New quotation' })).not.toBeOnTheScreen();
  });
});

describe('one quotation', () => {
  it.each([
    ['draft', ['Change the terms', 'Send for approval', 'Delete']],
    ['in_review', []],
    ['approved', ['Record as sent', 'New revision']],
    ['sent', ['Record as accepted', 'Record as declined', 'New revision']],
    ['expired', ['Record as accepted', 'Record as declined', 'New revision']],
    ['accepted', []],
  ] as const)('%s, offers what leads on from there', async (status, names) => {
    answerSales({ [`get ${ONE}`]: ok(quotation({ status })) });
    await startApp('/sales/q-1');
    expect(await screen.findByText(/Field instruments/)).toBeOnTheScreen();
    expect(offered(...ACTIONS)).toEqual(names);
  });

  it('makes an accepted one into a contract, for whoever may make one', async () => {
    const accepted = quotation({ status: 'accepted' });
    answerSales({ [`get ${ONE}`]: ok(accepted) }, { ...MANAGER, 'contracts.create': 'own' });
    const router = await startApp('/sales/q-1');
    await press('Make a contract');
    await waitFor(() => expect(router.getPathname()).toBe('/contracts/new'));
    expect(router.getSearchParams()).toMatchObject({ quotationId: 'q-1' });
  });

  it('offers only what the API says the user may, and hides costs it left out', async () => {
    const seen = { can_update: false, can_delete: false, can_see_costs: false };
    const costless = { cost_total: undefined, margin: undefined, margin_percent: undefined };
    answerSales({ [`get ${ONE}`]: ok(quotation(seen, costless)) }, ENGINEER);
    await startApp('/sales/q-1');
    expect(await screen.findByText(/Field instruments/)).toBeOnTheScreen();
    expect(offered(...ACTIONS)).toEqual([]);
    expect(screen.queryByText('Cost and margin')).not.toBeOnTheScreen();
  });

  it('shows the costs, the margin, and lines still without a cost', async () => {
    answerSales({ [`get ${ONE}`]: ok(quotation({}, { uncosted_lines: 2 })) });
    await startApp('/sales/q-1');
    expect(await screen.findByText('Cost and margin')).toBeOnTheScreen();
    expect(screen.getByText('Costs missing')).toBeOnTheScreen();
  });

  it('goes for approval with its version', async () => {
    const after = quotation({ status: 'in_review', version: 4 });
    answerSales({ [`post ${ONE}/actions/submit`]: ok(after) });
    await startApp('/sales/q-1');
    await press('Send for approval');
    expect(await screen.findByText('Sent for approval')).toBeOnTheScreen();
    expect(sent('post', `${ONE}/actions/submit`)).toEqual({ version: 3, request_type_id: null });
  });

  it('starts a new revision once confirmed', async () => {
    const before = quotation({ status: 'approved' });
    const after = quotation({ status: 'draft', revision_no: 2, version: 4 });
    answerSales({ [`get ${ONE}`]: ok(before), [`post ${ONE}/actions/revise`]: ok(after) });
    await startApp('/sales/q-1');
    const alert = confirmWith('New revision');
    await press('New revision');
    expect(alert).toHaveBeenCalledWith(
      'Make a new revision?',
      expect.stringMatching(/^The new revision starts as a copy/),
      expect.anything(),
      expect.anything(),
    );
    expect(await screen.findByText('New revision started')).toBeOnTheScreen();
    expect(sent('post', `${ONE}/actions/revise`)).toEqual({ version: 3 });
  });

  it('opens the forms of the bill while it may change, and none after', async () => {
    answerSales();
    const router = await startApp('/sales/q-1');
    await press('Add a line');
    await waitFor(() => expect(router.getPathname()).toBe('/sales/q-1/lines/new'));
    expect(router.getSearchParams()).toMatchObject({ sectionId: 'sc-1' });
  });

  it('shows a locked bill without its forms', async () => {
    answerSales({ [`get ${ONE}`]: ok(quotation({ status: 'approved' })) });
    await startApp('/sales/q-1');
    expect(await screen.findByText(/Field instruments/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Add a line' })).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Add a section' })).not.toBeOnTheScreen();
  });

  it('is deleted once confirmed, then the list shows again', async () => {
    answerSales({ [`delete ${ONE}`]: { status: 204, data: null } });
    const router = await startApp('/sales/q-1');
    confirmWith('Delete');
    await press('Delete');
    await waitFor(() => expect(requestsTo('delete', ONE)).toHaveLength(1));
    await waitFor(() => expect(router.getPathname()).toBe('/sales'));
  });
});

describe('Home', () => {
  const SUMMARY = {
    statuses: [
      { status: 'draft', count: 5, values: [{ amount: '90000.0000', currency: 'EGP' }] },
      { status: 'sent', count: 2, values: [{ amount: '1500000.0000', currency: 'EGP' }] },
    ],
  };

  it('shows how many wait for an answer, and what they come to', async () => {
    answerSales({ 'get /quotations/summary': ok(SUMMARY) });
    const router = await startApp('/home');
    const sentOnes = await button('Quotations awaiting an answer');
    await waitFor(() => expect(sentOnes).toHaveAccessibilityValue({ text: /^2, EGP.*1,500,000/ }));
    await press('Quotations awaiting an answer');
    await waitFor(() => expect(router.getPathname()).toBe('/sales'));
  });

  it('counts none when nothing was sent', async () => {
    answerSales({ 'get /quotations/summary': ok({ statuses: [] }) }, ENGINEER);
    await startApp('/home');
    const sentOnes = await button('Quotations awaiting an answer');
    await waitFor(() => expect(sentOnes).toHaveAccessibilityValue({ text: '0' }));
  });
});
