import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { answerCrm, asked, button, choose, offered, press, sent, type } from './crmApp';
import { added, ENGINEER, ME, NOW, ok, opportunity, SARA, stage, SUMMARY } from './crmFixtures';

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

const ONE = '/opportunities/o-1';
const MOVE = `${ONE}/actions/move`;
const CARD = /^SCADA for Tanta, Delta Water/;
const MOVE_CARD = 'Move SCADA for Tanta to another stage';

describe('the board', () => {
  it('has a column for each stage, with what it holds, and cards only where there are any', async () => {
    answerCrm();
    const router = await startApp('/crm/pipeline');
    expect(await screen.findByLabelText(/^Quotation, 1, EGP.*1,200,000/)).toBeOnTheScreen();
    expect(screen.getAllByText('Nothing in this stage.')).toHaveLength(3);
    expect(requestsTo('get', '/opportunities')).toHaveLength(1);
    expect(asked('/opportunities')).toMatchObject({
      stage_id: stage('Quotation').id,
      sort: 'expected_close_on',
      limit: 10,
    });
    await press(CARD);
    await waitFor(() => expect(router.getPathname()).toBe('/crm/opportunities/o-1'));
  });

  it('moves a card by its button', async () => {
    answerCrm({ [`post ${MOVE}`]: ok(opportunity({ stage: stage('Won') })) });
    await startApp('/crm/pipeline');
    await press(MOVE_CARD);
    expect(await button('Won')).toBeOnTheScreen();
    expect(offered('Quotation', 'Old stage')).toEqual([]);
    await press('Won');
    expect(await screen.findByText('Moved to Won')).toBeOnTheScreen();
    expect(sent('post', MOVE)).toEqual({ version: 4, stage_id: stage('Won').id });
  });

  it('asks why one is lost, in a form of its own', async () => {
    answerCrm({ [`post ${MOVE}`]: ok(opportunity({ stage: stage('Lost') })) });
    const router = await startApp('/crm/pipeline');
    await press(MOVE_CARD);
    await press('Lost');
    await waitFor(() => expect(router.getPathname()).toBe('/crm/opportunities/o-1/move'));
    expect(requestsTo('post', MOVE)).toHaveLength(0);
    await press('Move');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await choose(/^Reason for losing/, 'Price');
    await type('Note', 'Too expensive');
    await press('Move');
    await waitFor(() => expect(requestsTo('post', MOVE)).toHaveLength(1));
    expect(sent('post', MOVE)).toEqual({
      version: 4,
      stage_id: stage('Lost').id,
      lost_reason_id: 'r-price',
      note: 'Too expensive',
    });
  });

  it('lets a card be moved only by whoever may change it', async () => {
    const mine = opportunity({ id: 'o-2', title: 'Panels for Banha', owner: ME });
    answerCrm({ 'get /opportunities': page([opportunity(), mine]) }, ENGINEER);
    await startApp('/crm/pipeline');
    expect(await button('Move Panels for Banha to another stage')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: MOVE_CARD })).toBeNull();
  });

  it('shows the first ten of a stage, and the list shows them all', async () => {
    const full = SUMMARY.stages.map((each) =>
      each.stage.name_en === 'Quotation' ? { ...each, count: 12 } : each,
    );
    answerCrm({ 'get /opportunities/summary': ok({ ...SUMMARY, stages: full }) });
    await startApp('/crm/pipeline');
    await press('Show all 12');
    expect(
      await screen.findByRole('radio', { name: 'Stage: Quotation', checked: true }),
    ).toBeTruthy();
    expect(asked('/opportunities')).toMatchObject({ stage_id: stage('Quotation').id });
    expect(asked('/opportunities').limit).not.toBe(10);
  });

  it('sums only what the user looks at', async () => {
    answerCrm();
    await startApp('/crm/pipeline');
    await fireEvent.press(await screen.findByRole('radio', { name: /Mine/ }));
    await waitFor(() =>
      expect(asked('/opportunities/summary')).toMatchObject({ owner_user_id: ME.id }),
    );
    await waitFor(() => expect(asked('/opportunities')).toMatchObject({ owner_user_id: ME.id }));
  });

  it('says what went wrong, and tries again', async () => {
    answerCrm({ 'get /opportunities/summary': { status: 500, data: envelope('internal_error') } });
    await startApp('/crm/pipeline');
    const reads = () => requestsTo('get', '/opportunities/summary').length;
    await waitFor(() => expect(reads()).toBeGreaterThan(0));
    // The app tries twice more on its own first.
    await act(async () => jest.advanceTimersByTimeAsync(20_000));
    expect(reads()).toBe(3);
    await press('Try again');
    await waitFor(() => expect(reads()).toBe(4));
  });
});

describe('the list and the calendar', () => {
  it('searches and narrows to a stage on the server', async () => {
    answerCrm();
    await startApp('/crm/pipeline');
    await fireEvent.press(await screen.findByRole('tab', { name: 'List' }));
    expect(await button(/^SCADA for Tanta.*Quotation/)).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('radio', { name: /Won/ }));
    await waitFor(() =>
      expect(asked('/opportunities')).toMatchObject({ stage_id: stage('Won').id }),
    );
    answerCrm({ 'get /opportunities': page([]) });
    await type('Search by title or number', 'nothing');
    await waitFor(() => expect(asked('/opportunities')).toMatchObject({ q: 'nothing' }));
    await press('Clear filters');
    await waitFor(() => expect(asked('/opportunities').stage_id).toBeUndefined());
  });

  it('shows on each day what is expected to close', async () => {
    answerCrm();
    const router = await startApp('/crm/pipeline');
    await fireEvent.press(await screen.findByRole('tab', { name: 'Calendar' }));
    expect(await screen.findByText('Nothing is expected to close on this day')).toBeOnTheScreen();
    await press(/30 December 2026.*Expected to close: 1/);
    await press(/^SCADA for Tanta/);
    await waitFor(() => expect(router.getPathname()).toBe('/crm/opportunities/o-1'));
    const months = requestsTo('get', '/opportunities').map(({ params }) => params as object);
    expect(months).toContainEqual(
      expect.objectContaining({ outcome: 'open', expected_close_on__gte: '2026-11-29' }),
    );
  });
});

describe('one opportunity', () => {
  it('says what it is worth, how likely it is, and how it got here', async () => {
    const steps = [
      {
        id: 'h-2',
        from_stage: stage('New lead'),
        to_stage: stage('Quotation'),
        note: 'Offer sent',
        created_by: SARA,
        created_at: '2026-12-12T09:00:00Z',
      },
      {
        id: 'h-1',
        from_stage: null,
        to_stage: stage('New lead'),
        note: null,
        created_by: SARA,
        created_at: '2026-12-10T09:00:00Z',
      },
    ];
    answerCrm({ [`get ${ONE}/stage-changes`]: ok({ items: steps }) });
    await startApp('/crm/opportunities/o-1');
    expect(await screen.findByText('60%')).toBeOnTheScreen();
    expect(screen.getByText('Expected to close on 30 Dec 2026')).toBeOnTheScreen();
    expect(await screen.findByText('From New lead · Offer sent')).toBeOnTheScreen();
    expect(await button(/^Call about the offer/)).toBeOnTheScreen();
    expect(asked('/crm-activities')).toMatchObject({ opportunity_id: 'o-1' });
    expect(offered('Move to another stage', 'Edit', 'Delete')).toHaveLength(3);
  });

  it('that is lost says why, and is edited only once it is open again', async () => {
    const lost = opportunity({
      stage: stage('Lost'),
      probability: '0.00',
      closed_at: '2026-12-15T09:00:00Z',
      lost_reason: { id: 'r-price', name_en: 'Price', name_ar: null },
    });
    answerCrm({ [`get ${ONE}`]: ok(lost) });
    await startApp('/crm/opportunities/o-1');
    expect(await screen.findByText('Price')).toBeOnTheScreen();
    expect(screen.getByText('Closed on 15 Dec 2026')).toBeOnTheScreen();
    expect(offered('Move to another stage', 'Edit')).toEqual(['Move to another stage']);
  });

  it('is deleted once confirmed', async () => {
    answerCrm({ [`delete ${ONE}`]: { status: 204 } });
    const alert = confirmWith('Delete');
    await startApp('/crm/opportunities/o-1');
    await press('Delete');
    await waitFor(() => expect(requestsTo('delete', ONE)).toHaveLength(1));
    expect(alert).toHaveBeenCalledWith(
      'Delete SCADA for Tanta?',
      expect.any(String),
      expect.anything(),
      expect.anything(),
    );
  });
});

describe('the form', () => {
  it('a new one takes its customer, and somebody to talk to there', async () => {
    answerCrm({ 'post /opportunities': added(opportunity()) });
    const router = await startApp('/crm/opportunities/new');
    await type(/^Title/, 'SCADA for Tanta');
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await choose(/^Customer/, /^Delta Water/);
    await choose(/^Contact/, /^Mona/);
    await type('Likelihood in percent', '120');
    await press('Save');
    expect(await screen.findByText(/Enter a number from 0 to 100/)).toBeOnTheScreen();
    await type('Likelihood in percent', '');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/crm/opportunities/o-1'));
    const body = sent('post', '/opportunities') as Record<string, unknown>;
    expect(body).toMatchObject({ customer_id: 'c-1', contact_id: 'p-1', stage_id: null });
    // As likely as its stage says, and nobody's but whoever adds it.
    expect(body).not.toHaveProperty('probability');
    expect(body).not.toHaveProperty('owner_user_id');
  });

  it('an edited one keeps its customer and its stage', async () => {
    const saved = opportunity({ title: 'SCADA for Tanta, phase 2' });
    answerCrm({ [`patch ${ONE}`]: ok(saved) });
    await startApp('/crm/opportunities/o-1/edit');
    expect(await screen.findByLabelText(/^Title/)).toHaveDisplayValue('SCADA for Tanta');
    expect(offered('Customer', 'Stage')).toEqual([]);
    await type(/^Title/, 'SCADA for Tanta, phase 2');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', ONE)).toHaveLength(1));
    const body = sent('patch', ONE) as Record<string, unknown>;
    expect(body).toMatchObject({
      title: 'SCADA for Tanta, phase 2',
      probability: '60',
      estimated_value: '1200000',
      currency_code: 'EGP',
      version: 4,
    });
    expect(body).not.toHaveProperty('customer_id');
    expect(body).not.toHaveProperty('stage_id');
  });
});
