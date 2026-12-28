import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { answerProjects, asked, button, offered, press, sent, type } from './projectsApp';
import { listed, MEMBER, NOW, ok, project } from './projectsFixtures';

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

const ONE = '/projects/p-1';
const ACTIONS = [
  'Change the details',
  'Record as started',
  'Resume',
  'Record as completed',
  'Put on hold',
  'Close',
  'Open the contract',
  'Cancel the project',
  'Delete',
];

describe('the list', () => {
  it('shows each with its customer, progress, and day, and opens one', async () => {
    answerProjects({
      'get /projects': page([
        listed(),
        listed({
          id: 'p-2',
          name: 'Monitoring research',
          number: 'PRJ-2026-00002',
          customer: null,
          due_on: '2026-12-01',
          overdue: true,
        }),
      ]),
    });
    const router = await startApp('/projects');
    expect(
      await button(/^Pump station SCADA.*PRJ-2026-00001.*Delta Water.*33% done.*Due 30 Jun 2027/),
    ).toBeOnTheScreen();
    expect(await button(/^Monitoring research.*Late: was due 1 Dec 2026/)).toBeOnTheScreen();
    await press(/^Pump station SCADA/);
    await waitFor(() => expect(router.getPathname()).toBe('/projects/p-1'));
  });

  it('shows those that are over together', async () => {
    answerProjects();
    await startApp('/projects');
    await fireEvent.press(await screen.findByRole('radio', { name: /Closed or cancelled/ }));
    await waitFor(() =>
      expect(asked('/projects')).toMatchObject({ status: ['closed', 'cancelled'] }),
    );
  });

  it('shows those that the user manages', async () => {
    answerProjects();
    await startApp('/projects');
    await fireEvent.press(await screen.findByRole('radio', { name: /Managed by me/ }));
    await waitFor(() => expect(asked('/projects')).toHaveProperty('manager_user_id'));
  });

  it('offers no new one without the grant', async () => {
    answerProjects({}, MEMBER);
    await startApp('/projects');
    expect(await button(/^Pump station SCADA/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'New project' })).not.toBeOnTheScreen();
  });

  it('is closed without projects.view, and asks the API nothing', async () => {
    answerProjects({}, { 'crm.view': 'own' });
    await startApp('/projects');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', '/projects')).toEqual([]);
  });
});

describe('one project', () => {
  it.each([
    [
      'planning',
      [
        'Change the details',
        'Record as started',
        'Open the contract',
        'Cancel the project',
        'Delete',
      ],
    ],
    [
      'active',
      [
        'Change the details',
        'Record as completed',
        'Put on hold',
        'Open the contract',
        'Cancel the project',
      ],
    ],
    ['on_hold', ['Change the details', 'Resume', 'Open the contract', 'Cancel the project']],
    ['completed', ['Change the details', 'Close', 'Open the contract']],
    ['closed', ['Open the contract']],
    ['cancelled', ['Open the contract']],
  ] as const)('%s, offers what leads on from there', async (status, names) => {
    answerProjects({ [`get ${ONE}`]: ok(project({ status, can_delete: status === 'planning' })) });
    await startApp(ONE);
    expect(await button('Open the contract')).toBeOnTheScreen();
    expect(offered(...ACTIONS)).toEqual(names);
  });

  it('shows its progress, details, and members', async () => {
    answerProjects();
    await startApp(ONE);
    expect(await screen.findByText('33% done')).toBeOnTheScreen();
    expect(screen.getByText('CON-2026-00001 · Pump station SCADA')).toBeOnTheScreen();
    expect(screen.getByText(/EGP\s?1,000,000.00/)).toBeOnTheScreen();
    expect(screen.getByText('Automation')).toBeOnTheScreen();
    expect(await button(/^Lina \(synthetic\).*Site engineer/)).toBeOnTheScreen();
  });

  it('says so without a contract, a value, or members, and changes nothing without grants', async () => {
    const plain = project({
      contract: null,
      customer: null,
      can_update: false,
      can_delete: false,
      can_manage_members: false,
      can_see_costs: false,
    });
    delete plain.contract_value;
    answerProjects(
      { [`get ${ONE}`]: ok(plain), [`get ${ONE}/members`]: ok({ items: [] }) },
      MEMBER,
    );
    await startApp(ONE);
    expect(await screen.findByText('Without a contract')).toBeOnTheScreen();
    expect(await screen.findByText('Nobody was added yet')).toBeOnTheScreen();
    expect(screen.queryByText('Contract value before tax')).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'New member' })).not.toBeOnTheScreen();
    expect(offered(...ACTIONS)).toEqual([]);
  });

  it('resumes at once, with its version', async () => {
    const held = project({ status: 'on_hold', status_reason: 'Synthetic: the site is flooded' });
    answerProjects({
      [`get ${ONE}`]: ok(held),
      [`post ${ONE}/actions/resume`]: ok(project({ status: 'active' })),
    });
    await startApp(ONE);
    expect(await screen.findByText('Why: Synthetic: the site is flooded')).toBeOnTheScreen();
    await press('Resume');
    expect(await screen.findByText('Resumed')).toBeOnTheScreen();
    expect(sent('post', `${ONE}/actions/resume`)).toEqual({ version: 3 });
  });
});

describe('moving it on', () => {
  it('starts on a day, today by default', async () => {
    answerProjects({ [`post ${ONE}/actions/start`]: ok(project({ status: 'active' })) });
    await startApp(`${ONE}/step?step=start`);
    expect(await screen.findByText('PRJ-2026-00001 · Pump station SCADA')).toBeOnTheScreen();
    await press('Record as started');
    expect(await screen.findByText('Recorded as started')).toBeOnTheScreen();
    expect(sent('post', `${ONE}/actions/start`)).toEqual({ version: 3, on: '2026-12-20' });
    expect(
      requestsTo('post', `${ONE}/actions/start`)[0]?.headers.get('Idempotency-Key'),
    ).toBeTruthy();
  });

  it('is held only with the reason, and no day', async () => {
    answerProjects({
      [`get ${ONE}`]: ok(project({ status: 'active' })),
      [`post ${ONE}/actions/hold`]: ok(project({ status: 'on_hold' })),
    });
    await startApp(`${ONE}/step?step=hold`);
    await press('Put on hold');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    expect(requestsTo('post', `${ONE}/actions/hold`)).toEqual([]);
    await type(/^Why/, 'Synthetic: waiting for the panels');
    await press('Put on hold');
    await waitFor(() => expect(requestsTo('post', `${ONE}/actions/hold`)).toHaveLength(1));
    expect(sent('post', `${ONE}/actions/hold`)).toEqual({
      version: 3,
      reason: 'Synthetic: waiting for the panels',
    });
  });

  it('is only read once the step is past', async () => {
    answerProjects({ [`get ${ONE}`]: ok(project({ status: 'closed' })) });
    await startApp(`${ONE}/step?step=complete`);
    expect(await screen.findByText(/Pump station SCADA/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Record as completed' })).not.toBeOnTheScreen();
  });
});
