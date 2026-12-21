import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { pickDate } from '@tests/utils/datePicker';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { answerTenders, asked, choose, press, sent, type } from './tendersApp';
import { added, deadline, ENGINEER, NOW, OFFER, ok, PROPOSAL, tender } from './tendersFixtures';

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
/** On the device's clock, which the form reads as Cairo's. */
const on = (day: number, hours = 0, minutes = 0) => new Date(2027, 0, day, hours, minutes);

describe('the tender form', () => {
  it('a new one takes its issuer and its submission deadline, then opens', async () => {
    answerTenders({ 'post /tenders': added(tender()) });
    const router = await startApp('/tenders/new');
    await type(/^Title/, 'Wastewater plant SCADA');
    await fireEvent(
      screen.getByRole('switch', { name: 'Asks for a technical offer' }),
      'valueChange',
      false,
    );
    await fireEvent(
      screen.getByRole('switch', { name: 'Asks for a commercial offer' }),
      'valueChange',
      false,
    );
    await press('Save');
    expect(await screen.findByText('It asks for one offer at least')).toBeOnTheScreen();
    expect(screen.getAllByText('Fill in this field.').length).toBeGreaterThan(0);
    await fireEvent(
      screen.getByRole('switch', { name: 'Asks for a commercial offer' }),
      'valueChange',
      true,
    );
    await choose(/^Issuer/, /^Delta Water/);
    await choose(/^Currency/, /^EGP/);
    await pickDate('Day it is due, required: Not chosen', on(5));
    await pickDate('Time it is due, required: Not chosen', on(5, 12));
    await type(/^Estimated value/, '2500000');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/tenders/t-1'));
    const body = sent('post', '/tenders') as Record<string, unknown>;
    expect(body).toMatchObject({
      kind: 'rfq',
      title: 'Wastewater plant SCADA',
      customer_id: 'c-1',
      currency_code: 'EGP',
      estimated_value: '2500000',
      submission_due_at: '2027-01-05T10:00:00.000Z',
      submission_remind_minutes_before: 1440,
      needs_technical_offer: false,
      needs_commercial_offer: true,
    });
    // Nobody chosen: whoever adds it is in charge.
    expect(body).not.toHaveProperty('owner_user_id');
  });

  it('an edited one keeps its issuer and sends its version', async () => {
    answerTenders({ [`patch ${ONE}`]: ok(tender({ version: 3 })) });
    await startApp('/tenders/t-1/edit');
    expect(await screen.findByLabelText(/^Title/)).toHaveDisplayValue('Wastewater plant SCADA');
    expect(screen.queryByRole('button', { name: /^Issuer/ })).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Remind me/ })).not.toBeOnTheScreen();
    await type(/^Issuer's reference/, 'SYN-RFP-18');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', ONE)).toHaveLength(1));
    const body = sent('patch', ONE) as Record<string, unknown>;
    expect(body).toMatchObject({
      version: 2,
      reference: 'SYN-RFP-18',
      submission_due_at: '2027-01-05T10:00:00.000Z',
    });
    expect(body).not.toHaveProperty('customer_id');
    expect(body).not.toHaveProperty('submission_remind_minutes_before');
  });
});

describe('a deadline', () => {
  it('of another kind is named, then added', async () => {
    const after = deadline({ id: 'dl-3', kind: 'other', title: 'Bid bond' });
    answerTenders({ [`post ${ONE}/deadlines`]: added(after) });
    await startApp('/tenders/t-1/deadlines/new');
    await choose(/^What it is/, 'Other');
    await pickDate('Day, required: Not chosen', on(3));
    await pickDate('Time, required: Not chosen', on(3, 14, 30));
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await type(/^Name/, 'Bid bond');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', `${ONE}/deadlines`)).toHaveLength(1));
    expect(sent('post', `${ONE}/deadlines`)).toEqual({
      kind: 'other',
      title: 'Bid bond',
      due_at: '2027-01-03T12:30:00.000Z',
      remind_minutes_before: 1440,
    });
  });

  it('of the submission keeps its kind and stays', async () => {
    answerTenders({ [`patch ${ONE}/deadlines/dl-1`]: ok(deadline({ version: 2 })) });
    await startApp('/tenders/t-1/deadlines/dl-1');
    expect(await screen.findByText('Submission')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^What it is/ })).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Delete' })).not.toBeOnTheScreen();
    await pickDate('Time, required: 12:00', on(5, 15));
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', `${ONE}/deadlines/dl-1`)).toHaveLength(1));
    expect(sent('patch', `${ONE}/deadlines/dl-1`)).toMatchObject({
      version: 1,
      due_at: '2027-01-05T13:00:00.000Z',
    });
  });

  it('of another kind is deleted once confirmed', async () => {
    const visit = deadline({ id: 'dl-2', kind: 'site_visit', due_at: '2026-12-22T08:00:00Z' });
    answerTenders({
      [`get ${ONE}`]: ok(tender({ deadlines: [visit, deadline()] })),
      [`delete ${ONE}/deadlines/dl-2`]: { status: 204, data: '' },
    });
    confirmWith('Delete');
    await startApp('/tenders/t-1/deadlines/dl-2');
    expect(await screen.findByRole('button', { name: /^What it is/ })).toBeOnTheScreen();
    await press('Delete');
    await waitFor(() => expect(requestsTo('delete', `${ONE}/deadlines/dl-2`)).toHaveLength(1));
  });
});

describe('the offers', () => {
  it('are one of its documents and a quotation to its issuer, sent with its version', async () => {
    answerTenders({
      'get /document-links': page([PROPOSAL]),
      'get /quotations': page([{ ...OFFER, customer: tender().customer }]),
      [`patch ${ONE}`]: ok(tender({ quotation_id: 'q-1', technical_link_id: 'k-1' })),
    });
    await startApp('/tenders/t-1/offers');
    await choose(/^Technical offer/, 'Technical proposal (synthetic)');
    await choose(/^Commercial offer/, /^SCADA offer/);
    expect(asked('/quotations')).toMatchObject({
      customer_id: 'c-1',
      status: ['approved', 'sent', 'accepted'],
    });
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', ONE)).toHaveLength(1));
    expect(sent('patch', ONE)).toEqual({
      version: 2,
      quotation_id: 'q-1',
      technical_link_id: 'k-1',
    });
  });

  it('leave out the quotation for whoever sees none', async () => {
    answerTenders({}, ENGINEER);
    await startApp('/tenders/t-1/offers');
    expect(await screen.findByRole('button', { name: /^Technical offer/ })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Commercial offer/ })).not.toBeOnTheScreen();
  });
});
