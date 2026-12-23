import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { answerContracts, headerOf, offered, press, sent, type } from './contractsApp';
import {
  ACTIVE,
  added,
  contract,
  listed,
  MANAGER,
  NOW,
  ok,
  variationDetail,
} from './contractsFixtures';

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

const ONE = '/contracts/k-1';
const QUOTATION = { id: 'q-1', number: 'QUO-2026-00001', title: 'SCADA offer' };

describe('a new contract', () => {
  it('is made from the quotation it was opened from, then opened', async () => {
    answerContracts({
      'get /quotations/q-1': ok(QUOTATION),
      'get /contracts': page([]),
      'post /contracts': added(contract()),
    });
    const router = await startApp('/contracts/new?quotationId=q-1');
    expect(await screen.findByText(/QUO-2026-00001 · SCADA offer/)).toBeOnTheScreen();
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/contracts/k-1'));
    expect(sent('post', '/contracts')).toEqual({
      quotation_id: 'q-1',
      title: null,
      starts_on: null,
      ends_on: null,
    });
    // Whether it was made already is asked of the quotation itself.
    expect(requestsTo('get', '/contracts')[0]?.params).toMatchObject({ quotation_id: 'q-1' });
  });

  it('opens the contract already made from it, instead of making another', async () => {
    answerContracts({
      'get /quotations/q-1': ok(QUOTATION),
      'get /contracts': page([listed()]),
    });
    const router = await startApp('/contracts/new?quotationId=q-1');
    expect(await screen.findByText(/CON-2026-00001 was made from it/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Save' })).not.toBeOnTheScreen();
    await press('Open the contract');
    await waitFor(() => expect(router.getPathname()).toBe('/contracts/k-1'));
  });
});

describe('its parts', () => {
  it('adds a milestone billed on a day', async () => {
    answerContracts({ [`post ${ONE}/milestones`]: added(contract()) });
    await startApp('/contracts/k-1/milestones/new');
    await type(/^What it is for/, 'Commissioning');
    await type(/^Amount before tax, in EGP/, '١٥٠٠٠٠');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', `${ONE}/milestones`)).toHaveLength(1));
    expect(sent('post', `${ONE}/milestones`)).toEqual({
      title: 'Commissioning',
      amount: '150000',
      due_on: null,
    });
  });

  it('records a guarantee as given back once confirmed', async () => {
    answerContracts({ [`post ${ONE}/guarantees/g-1/actions/release`]: ok(contract()) });
    const alert = confirmWith('Record as given back');
    await startApp('/contracts/k-1/guarantees/g-1');
    await press('Record as given back');
    expect(await screen.findByText('Recorded as given back')).toBeOnTheScreen();
    expect(alert.mock.calls[0]?.[0]).toBe('Given back?');
    expect(sent('post', `${ONE}/guarantees/g-1/actions/release`)).toEqual({ version: 1 });
  });
});

describe('a variation order', () => {
  const VARIATION = '/contract-variations/v-1';
  const ACTS = `${ONE}/variations/v-1/actions`;

  it('is raised without a cost estimate by whoever may not see figures', async () => {
    const plain = contract({ ...ACTIVE, can_see_financials: false });
    answerContracts(
      { [`get ${ONE}`]: ok(plain), [`post ${ONE}/variations`]: added(variationDetail()) },
      { ...MANAGER, 'contracts.financials.view': 'own' },
    );
    const router = await startApp('/contracts/k-1/variations/new');
    await type(/^Title/, 'One pump less');
    await type(/^Change in value, in EGP/, '-40000');
    expect(screen.queryByLabelText(/^Cost estimate/)).not.toBeOnTheScreen();
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/contracts/variations/v-1'));
    expect(sent('post', `${ONE}/variations`)).toEqual({
      title: 'One pump less',
      description: null,
      amount: '-40000',
      extension_days: 0,
      bill_on: null,
    });
  });

  it('changes nothing refused before sending', async () => {
    answerContracts({ [`get ${ONE}`]: ok(contract(ACTIVE)) });
    await startApp('/contracts/k-1/variations/new');
    await type(/^Title/, 'Nothing');
    await type(/^Change in value, in EGP/, '0');
    await press('Save');
    expect(await screen.findByText('It changes the value, the end, or both')).toBeOnTheScreen();
    expect(requestsTo('post', `${ONE}/variations`)).toHaveLength(0);
  });

  it.each([
    ['draft', ['Change the variation', 'Send for approval', 'Open the contract', 'Delete']],
    ['approved', ['Record as accepted', 'Record as declined', 'Open the contract']],
    ['accepted', ['Open the contract']],
  ] as const)('%s, offers what leads on from there', async (status, names) => {
    answerContracts({ [`get ${VARIATION}`]: ok(variationDetail({ status })) });
    await startApp('/contracts/variations/v-1');
    expect(await screen.findByText('Two more pumps')).toBeOnTheScreen();
    expect(
      offered(
        'Change the variation',
        'Send for approval',
        'Record as accepted',
        'Record as declined',
        'Open the contract',
        'Delete',
      ),
    ).toEqual(names);
  });

  it('accepted by the customer amends the contract, with a key', async () => {
    const approved = variationDetail({ status: 'approved', approved_at: '2026-12-18T10:00:00Z' });
    answerContracts({
      [`get ${VARIATION}`]: ok(approved),
      [`post ${ACTS}/accept`]: ok({ ...approved, status: 'accepted' }),
    });
    await startApp('/contracts/variations/v-1/answer?answer=accept');
    expect(await screen.findByText(/Accepting amends the contract at once/)).toBeOnTheScreen();
    await type(/^What the customer said/, 'Synthetic: agreed by letter');
    await press('Record as accepted');
    expect(await screen.findByText('Accepted: the contract is amended')).toBeOnTheScreen();
    expect(sent('post', `${ACTS}/accept`)).toEqual({
      version: 1,
      answered_on: '2026-12-20',
      note: 'Synthetic: agreed by letter',
    });
    expect(headerOf('post', `${ACTS}/accept`, 'Idempotency-Key')).toBeTruthy();
  });
});
