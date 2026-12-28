import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import {
  answerContracts,
  asked,
  button,
  headerOf,
  offered,
  press,
  sent,
  type,
} from './contractsApp';
import {
  ACTIVE,
  contract,
  ENGINEER,
  listed,
  MANAGER,
  milestone,
  NOW,
  ok,
  variation,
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
const ACTIONS = [
  'Change the terms',
  'Send for approval',
  'Record as signed',
  'Record as completed',
  'Terminate',
  'Open the quotation',
  'Delete',
];

describe('the list', () => {
  it('shows each with its customer, value, and days, and opens one', async () => {
    answerContracts({
      'get /contracts': page([
        listed(),
        listed({
          id: 'k-2',
          number: 'CON-2026-00002',
          title: 'Lift station BMS',
          status: 'active',
        }),
      ]),
    });
    const router = await startApp('/contracts');
    expect(
      await button(/^Lift station BMS.*CON-2026-00002.*Delta Water.*1 Jan 2027 to 31 Dec 2027/),
    ).toBeOnTheScreen();
    expect(asked('/contracts').sort).toBeUndefined();
    await press(/^Pump station SCADA/);
    await waitFor(() => expect(router.getPathname()).toBe('/contracts/k-1'));
  });

  it('shows the rejected and the terminated together', async () => {
    answerContracts();
    await startApp('/contracts');
    await fireEvent.press(await screen.findByRole('radio', { name: /Rejected or terminated/ }));
    await waitFor(() =>
      expect(asked('/contracts')).toMatchObject({ status: ['rejected', 'terminated'] }),
    );
  });

  it('offers no new one without the grant', async () => {
    answerContracts({}, ENGINEER);
    await startApp('/contracts');
    expect(await button(/^Pump station SCADA/)).toBeOnTheScreen();
    expect(screen.queryByRole('radio', { name: /^Mine/ })).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'New contract' })).not.toBeOnTheScreen();
  });
});

describe('one contract', () => {
  it.each([
    ['draft', ['Change the terms', 'Send for approval', 'Open the quotation', 'Delete']],
    ['in_review', ['Open the quotation']],
    ['approved', ['Record as signed', 'Terminate', 'Open the quotation']],
    ['active', ['Record as completed', 'Terminate', 'Open the quotation']],
    ['completed', ['Open the quotation']],
  ] as const)('%s, offers what leads on from there', async (status, names) => {
    answerContracts({ [`get ${ONE}`]: ok(contract({ status, can_delete: status === 'draft' })) });
    await startApp(ONE);
    expect(await screen.findByText('Pump station SCADA')).toBeOnTheScreen();
    expect(offered(...ACTIONS)).toEqual(names);
  });

  it('starts its project once it is signed, for whoever may start one', async () => {
    const grants = { ...MANAGER, 'projects.create': 'organization' };
    answerContracts({ [`get ${ONE}`]: ok(contract(ACTIVE)) }, grants);
    const router = await startApp(ONE);
    await press('Start its project');
    await waitFor(() => expect(router.getPathname()).toBe('/projects/new'));
    expect(router.getSearchParams()).toMatchObject({ contractId: 'k-1' });
  });

  it('shows its terms, milestones, and guarantees, and its figures', async () => {
    answerContracts();
    await startApp(ONE);
    expect(await screen.findByText(/10% · EGP\s?100,000.00/)).toBeOnTheScreen();
    expect(screen.getByText('Cost and margin')).toBeOnTheScreen();
    expect(screen.getByText('30%')).toBeOnTheScreen();
    expect(await button(/^Delivery of the panels.*60%.*1 Mar 2027/)).toBeOnTheScreen();
    expect(await button(/^Handover.*On an event/)).toBeOnTheScreen();
    expect(await button(/^Performance.*Synthetic Bank.*Expires 31 Dec 2027/)).toBeOnTheScreen();
    expect(screen.queryByText("The milestones don't add up yet")).not.toBeOnTheScreen();
  });

  it('leaves its figures out without their grant', async () => {
    const plain = contract({ can_see_financials: false, can_update: false, can_delete: false });
    delete plain.expected_cost;
    delete plain.margin;
    delete plain.margin_percent;
    answerContracts({ [`get ${ONE}`]: ok(plain) }, ENGINEER);
    await startApp(ONE);
    expect(await screen.findByText('Pump station SCADA')).toBeOnTheScreen();
    expect(screen.queryByText('Cost and margin')).not.toBeOnTheScreen();
    expect(offered(...ACTIONS)).toEqual([]);
    expect(screen.queryByRole('button', { name: 'New milestone' })).not.toBeOnTheScreen();
  });

  it('says what its milestones come to while they fall short', async () => {
    const short = contract({
      milestones: [milestone()],
      milestones_total: { amount: '600000.0000', currency: 'EGP' },
    });
    answerContracts({ [`get ${ONE}`]: ok(short) });
    const router = await startApp(ONE);
    expect(
      await screen.findByText(/They come to EGP\s?600,000.00 of EGP\s?1,000,000.00/),
    ).toBeOnTheScreen();
    await press('New milestone');
    await waitFor(() => expect(router.getPathname()).toBe('/contracts/k-1/milestones/new'));
  });

  it('is sent for approval with its version', async () => {
    answerContracts({
      [`post ${ONE}/actions/submit`]: ok(contract({ status: 'in_review', version: 4 })),
    });
    await startApp(ONE);
    await press('Send for approval');
    await waitFor(() => expect(requestsTo('post', `${ONE}/actions/submit`)).toHaveLength(1));
    expect(sent('post', `${ONE}/actions/submit`)).toEqual({ version: 3, request_type_id: null });
  });

  it('lists its variations, and opens one', async () => {
    answerContracts({
      [`get ${ONE}`]: ok(contract(ACTIVE)),
      [`get ${ONE}/variations`]: ok([variation()]),
    });
    const router = await startApp(ONE);
    expect(
      await button(/^Two more pumps.*V1.*\+EGP\s?120,000.00.*30 days longer/),
    ).toBeOnTheScreen();
    await press(/^Two more pumps/);
    await waitFor(() => expect(router.getPathname()).toBe('/contracts/variations/v-1'));
  });

  it('raises a variation while the contract is active', async () => {
    answerContracts({
      [`get ${ONE}`]: ok(contract(ACTIVE)),
      [`get ${ONE}/variations`]: ok([]),
    });
    const router = await startApp(ONE);
    await press('New variation order');
    await waitFor(() => expect(router.getPathname()).toBe('/contracts/k-1/variations/new'));
  });
});

describe('signing, completing, and terminating', () => {
  const APPROVED = contract({ status: 'approved', approved_at: '2026-12-15T10:00:00Z' });

  it('signs on a day not after today, with a key', async () => {
    answerContracts({
      [`get ${ONE}`]: ok(APPROVED),
      [`post ${ONE}/actions/sign`]: ok({ ...APPROVED, status: 'active' }),
    });
    await startApp('/contracts/k-1/step?step=sign');
    expect(await screen.findByText(/CON-2026-00001 · Pump station SCADA/)).toBeOnTheScreen();
    await press('Record as signed');
    expect(await screen.findByText('Recorded as signed')).toBeOnTheScreen();
    expect(sent('post', `${ONE}/actions/sign`)).toEqual({ version: 3, signed_on: '2026-12-20' });
    expect(headerOf('post', `${ONE}/actions/sign`, 'Idempotency-Key')).toBeTruthy();
  });

  it('terminates only with the reason why', async () => {
    answerContracts({
      [`get ${ONE}`]: ok(contract(ACTIVE)),
      [`post ${ONE}/actions/terminate`]: ok(contract({ ...ACTIVE, status: 'terminated' })),
    });
    await startApp('/contracts/k-1/step?step=terminate');
    await press('Terminate');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await type(/^Why it was terminated/, 'Synthetic: the site was closed');
    await press('Terminate');
    await waitFor(() => expect(requestsTo('post', `${ONE}/actions/terminate`)).toHaveLength(1));
    expect(sent('post', `${ONE}/actions/terminate`)).toEqual({
      version: 3,
      terminated_on: '2026-12-20',
      reason: 'Synthetic: the site was closed',
    });
  });

  it('is only read once the step is past', async () => {
    answerContracts({ [`get ${ONE}`]: ok(contract({ status: 'completed' })) });
    await startApp('/contracts/k-1/step?step=complete');
    expect(await screen.findByText(/Pump station SCADA/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Record as completed' })).not.toBeOnTheScreen();
  });
});
