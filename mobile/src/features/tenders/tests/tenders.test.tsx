import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { answerTenders, asked, button, headerOf, offered, press, sent, type } from './tendersApp';
import { ENGINEER, listed, MANAGER, NOW, OFFER, ok, PROPOSAL, tender } from './tendersFixtures';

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

const ONE = '/tenders/t-1';
const ACTIONS = [
  'Change the tender',
  'Record as handed in',
  'Record as won',
  'Record as lost',
  'Record as not bid for',
  'Record as called off',
  'Delete',
];

describe('the list', () => {
  it('shows each with its issuer and deadline, the soonest first, and opens one', async () => {
    answerTenders({
      'get /tenders': page([
        listed(),
        listed({ id: 't-2', number: 'TND-2026-00002', title: 'Pump station BMS' }),
      ]),
    });
    const router = await startApp('/tenders');
    expect(
      await button(/^Pump station BMS.*TND-2026-00002.*Delta Water.*Due 5 Jan 2027/),
    ).toBeOnTheScreen();
    // No order asked for: the API's own, the soonest deadline first.
    expect(asked('/tenders').sort).toBeUndefined();
    await press(/^Wastewater plant SCADA/);
    await waitFor(() => expect(router.getPathname()).toBe('/tenders/t-1'));
  });

  it('shows the ones lost, not bid for, or called off together', async () => {
    answerTenders();
    await startApp('/tenders');
    await fireEvent.press(await screen.findByRole('radio', { name: /Lost, not bid for/ }));
    await waitFor(() =>
      expect(asked('/tenders')).toMatchObject({ status: ['lost', 'declined', 'cancelled'] }),
    );
  });

  it('offers no new one without the grant', async () => {
    answerTenders({}, { 'tenders.view': 'own' });
    await startApp('/tenders');
    expect(await button(/^Wastewater plant SCADA/)).toBeOnTheScreen();
    expect(screen.queryByRole('radio', { name: /^Mine/ })).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'New tender' })).not.toBeOnTheScreen();
  });

  it('opens the deadlines ahead of every tender, each opening its tender', async () => {
    answerTenders();
    const router = await startApp('/tenders');
    await press('Upcoming deadlines');
    expect(await button(/^Site visit.*TND-2026-00001.*Wastewater plant SCADA/)).toBeOnTheScreen();
    const filters = asked('/tender-deadlines');
    expect(filters).toMatchObject({ status: ['open', 'submitted'] });
    // From the moment the page opened.
    const from = Date.parse(String(filters.due_at__gte)) - NOW.getTime();
    expect(from).toBeGreaterThanOrEqual(0);
    expect(from).toBeLessThan(1000);
    await press(/^Site visit/);
    await waitFor(() => expect(router.getPathname()).toBe('/tenders/t-1'));
  });

  it('says when no deadline is ahead', async () => {
    answerTenders({ 'get /tender-deadlines': page([]) });
    await startApp('/tenders/deadlines');
    expect(await screen.findByText('No deadlines ahead')).toBeOnTheScreen();
  });
});

describe('one tender', () => {
  it.each([
    [
      'open',
      [
        'Change the tender',
        'Record as handed in',
        'Record as not bid for',
        'Record as called off',
        'Delete',
      ],
    ],
    ['submitted', ['Record as won', 'Record as lost', 'Record as called off']],
    ['awarded', []],
  ] as const)('%s, offers what leads on from there', async (status, names) => {
    const can_delete = status === 'open';
    answerTenders({ [`get ${ONE}`]: ok(tender({ status, can_delete })) });
    await startApp(ONE);
    expect(await screen.findByText('Wastewater plant SCADA')).toBeOnTheScreen();
    expect(offered(...ACTIONS)).toEqual(names);
  });

  it('makes a won one into a contract, for whoever may make one', async () => {
    const won = tender({ status: 'awarded' });
    answerTenders({ [`get ${ONE}`]: ok(won) }, { ...MANAGER, 'contracts.create': 'own' });
    const router = await startApp(ONE);
    await press('Make a contract');
    await waitFor(() => expect(router.getPathname()).toBe('/contracts/new'));
    expect(router.getSearchParams()).toMatchObject({ tenderId: 't-1' });
  });

  it('leaves handing it in and whether it was won to whoever may', async () => {
    const seen = { status: 'submitted' as const, can_submit: false, can_delete: false };
    answerTenders({ [`get ${ONE}`]: ok(tender(seen)) }, ENGINEER);
    await startApp(ONE);
    expect(await screen.findByText('Wastewater plant SCADA')).toBeOnTheScreen();
    expect(offered(...ACTIONS)).toEqual(['Record as called off']);
  });

  it('shows its offers, and opens the quotation handed in', async () => {
    const handedIn = tender({
      status: 'submitted',
      quotation_id: 'q-1',
      commercial_offer: OFFER,
      technical_link_id: 'k-1',
      submitted_at: '2027-01-04T09:30:00Z',
      submitted_revision_no: 2,
    });
    answerTenders({ [`get ${ONE}`]: ok(handedIn), 'get /document-links': page([PROPOSAL]) });
    const router = await startApp(ONE);
    // As its technical offer, and among its documents.
    expect(await screen.findAllByText('Technical proposal (synthetic)')).toHaveLength(2);
    expect(screen.getByText('Revision 2 handed in')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Choose the offers' })).not.toBeOnTheScreen();
    await press(/^Commercial offer.*QUO-00001/);
    await waitFor(() => expect(router.getPathname()).toBe('/sales/q-1'));
  });

  it('shows its deadlines, and adds one while it is pending', async () => {
    answerTenders();
    const router = await startApp(ONE);
    expect(await button(/^Submission.*5 Jan 2027/)).toBeOnTheScreen();
    await press('New deadline');
    await waitFor(() => expect(router.getPathname()).toBe('/tenders/t-1/deadlines/new'));
  });

  it('is handed in once confirmed, with its version', async () => {
    answerTenders({
      [`post ${ONE}/actions/submit`]: ok(tender({ status: 'submitted', version: 3 })),
    });
    const alert = confirmWith('Record as handed in');
    await startApp(ONE);
    await press('Record as handed in');
    expect(await screen.findByText('Recorded as handed in')).toBeOnTheScreen();
    expect(alert.mock.calls[0]?.[0]).toBe('Handed in?');
    expect(sent('post', `${ONE}/actions/submit`)).toEqual({ version: 2 });
  });

  it('says why the API refuses to hand it in, the offers still to choose shown', async () => {
    const missing = envelope('tenders.offer_missing', 'Add the offers this tender asks for first.');
    answerTenders({ [`post ${ONE}/actions/submit`]: { status: 409, data: missing } });
    confirmWith('Record as handed in');
    await startApp(ONE);
    expect(await screen.findAllByText('Not chosen yet')).toHaveLength(2);
    await press('Record as handed in');
    expect(await screen.findByText('Add the offers this tender asks for first.')).toBeOnTheScreen();
  });
});

describe('what became of it', () => {
  const SUBMITTED = tender({ status: 'submitted', submitted_at: '2026-12-18T09:30:00Z' });

  it('won takes its value, on a day not after today, with a key', async () => {
    answerTenders({
      [`get ${ONE}`]: ok(SUBMITTED),
      [`post ${ONE}/actions/award`]: ok({ ...SUBMITTED, status: 'awarded' }),
    });
    await startApp('/tenders/t-1/outcome?outcome=award');
    expect(await screen.findByText(/TND-2026-00001 · Wastewater plant SCADA/)).toBeOnTheScreen();
    await press('Record as won');
    expect(
      await screen.findByText('Enter an amount, with up to 4 decimal places'),
    ).toBeOnTheScreen();
    await type(/^Won for, in EGP/, '2350000');
    await press('Record as won');
    expect(await screen.findByText('Recorded as won')).toBeOnTheScreen();
    expect(sent('post', `${ONE}/actions/award`)).toEqual({
      version: 2,
      outcome_on: '2026-12-20',
      note: null,
      awarded_value: '2350000',
    });
    expect(headerOf('post', `${ONE}/actions/award`, 'Idempotency-Key')).toBeTruthy();
  });

  it('not bid for takes the reason why', async () => {
    answerTenders({ [`post ${ONE}/actions/decline`]: ok(tender({ status: 'declined' })) });
    await startApp('/tenders/t-1/outcome?outcome=decline');
    await press('Record as not bid for');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await type(/^Why it wasn't bid for/, 'Synthetic: outside our scope');
    await press('Record as not bid for');
    await waitFor(() => expect(requestsTo('post', `${ONE}/actions/decline`)).toHaveLength(1));
    expect(sent('post', `${ONE}/actions/decline`)).toMatchObject({
      note: 'Synthetic: outside our scope',
    });
    expect(sent('post', `${ONE}/actions/decline`)).not.toHaveProperty('awarded_value');
  });

  it('is only read once the tender can no longer come to it', async () => {
    answerTenders({ [`get ${ONE}`]: ok(tender({ status: 'awarded' })) });
    await startApp('/tenders/t-1/outcome?outcome=lose');
    expect(await screen.findByText(/Wastewater plant SCADA/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Record as lost' })).not.toBeOnTheScreen();
  });
});
