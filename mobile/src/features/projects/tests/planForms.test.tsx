import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { requestsTo } from '@tests/utils/mockApi';
import { screen, waitFor } from 'expo-router/testing-library';
import { Alert, type AlertButton } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import type { TaskRead } from '../api/planApi';
import {
  DRAWINGS,
  listedTask,
  milestone,
  part,
  PAYMENT,
  PLAN_ROUTES,
  PLANNER,
  SITE,
  task,
  tasksOf,
} from './planFixtures';
import { answerProjects, button, choose, offered, press, sent, type } from './projectsApp';
import { added, member, MEMBER, NOW, ok, OMAR, project } from './projectsFixtures';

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

const ONE = '/project-tasks/t-1';
const answer = (routes = {}, grants: Record<string, string> = PLANNER) =>
  answerProjects({ ...PLAN_ROUTES, ...routes }, grants);
const confirmed = () =>
  jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
    (buttons as AlertButton[] | undefined)?.[1]?.onPress?.();
  });

const ACTIONS = [
  'Start',
  'It can go on',
  'Record as done',
  'Something is in its way',
  'Reopen',
  'Change the task',
  'New subtask',
  'Cancel the task',
  'Delete',
];

describe('a task', () => {
  it.each([
    ['todo', ['Start', 'Change the task', 'New subtask', 'Cancel the task', 'Delete']],
    [
      'in_progress',
      [
        'Record as done',
        'Something is in its way',
        'Change the task',
        'New subtask',
        'Cancel the task',
      ],
    ],
    ['blocked', ['It can go on', 'Change the task', 'New subtask', 'Cancel the task']],
    ['done', ['Reopen']],
    ['cancelled', []],
  ] as const)('%s, offers its planner what leads on', async (status, names) => {
    answer({ [`get ${ONE}`]: ok(task({ status })) });
    await startApp('/projects/tasks/t-1');
    await button('Open the project');
    await waitFor(() => expect(offered(...ACTIONS)).toEqual(names));
  });

  it.each<[string, Partial<TaskRead>, string[]]>([
    ['whom it is given to', { can_manage: false }, ['Start']],
    ['others', { can_manage: false, can_work: false }, []],
  ])('offers %s what they may do', async (_who, rights, names) => {
    answer({ [`get ${ONE}`]: ok(task(rights)) }, MEMBER);
    await startApp('/projects/tasks/t-1');
    await button('Open the project');
    await waitFor(() => expect(requestsTo('get', '/projects/p-1')).not.toEqual([]));
    await waitFor(() => expect(offered(...ACTIONS)).toEqual(names));
  });

  it('shows what surrounds it, and keeps one that another waits for', async () => {
    const other = (id: string, title: string) => ({
      id,
      task_no: 7,
      title,
      status: 'todo' as const,
    });
    answer({
      [`get ${ONE}`]: ok(
        task({
          element_id: 'w-2',
          depends_on: [other('t-7', 'Survey the site')],
          needed_by: [other('t-8', 'Order the panels')],
          subtasks: [other('t-9', 'Draw panel A')],
        }),
      ),
    });
    await startApp('/projects/tasks/t-1');
    expect(await screen.findByText('1.1 Drawings')).toBeOnTheScreen();
    expect(screen.getByText('12.5 h')).toBeOnTheScreen();
    for (const name of [/^Survey the site/, /^Order the panels/, /^Draw panel A/]) {
      expect(await button(name)).toBeOnTheScreen();
    }
    expect(offered('Start', 'Delete')).toEqual(['Start']);
  });

  it('is deleted after asking', async () => {
    confirmed();
    answer({ [`delete ${ONE}`]: { status: 204 } });
    await startApp('/projects/tasks/t-1');
    await press('Delete');
    await waitFor(() => expect(requestsTo('delete', ONE)).toHaveLength(1));
  });

  it('says what is in its way', async () => {
    const url = `${ONE}/actions/block`;
    answer({
      [`get ${ONE}`]: ok(task({ status: 'in_progress', started_on: '2026-12-18' })),
      [`post ${url}`]: ok(task({ status: 'blocked' })),
    });
    await startApp('/projects/tasks/t-1/step?step=block');
    await type(/^What is in its way/, 'The panels are late');
    await press('Something is in its way');
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({ version: 2, reason: 'The panels are late' });
  });
});

describe('the task form', () => {
  it('adds one with whom it is given to, its part, and what it waits for', async () => {
    answer({
      'get /project-tasks': tasksOf(
        listedTask({ id: 't-7', task_no: 7, title: 'Survey the site' }),
      ),
      'post /projects/p-1/tasks': added(task()),
    });
    const router = await startApp('/projects/p-1/tasks/new');
    await type(/^What is to be done/, 'Draw the panels');
    await press(/^Given to/);
    await press(/^Lina/);
    await press('Done');
    await choose(/^Part of the work/, /^1\.1 Drawings/);
    await type(/^Planned hours/, '0');
    await press('Save');
    expect(await screen.findByText(/^Enter hours above zero/)).toBeOnTheScreen();
    await type(/^Planned hours/, '12.5');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/projects/tasks/t-1'));
    expect(sent('post', '/projects/p-1/tasks')).toEqual({
      title: 'Draw the panels',
      description: null,
      element_id: 'w-2',
      priority: 'normal',
      starts_on: null,
      due_on: null,
      planned_hours: '12.5',
      assignee_ids: ['e-lina'],
      depends_on_ids: [],
    });
  });

  it('adds a subtask under its task, which has no part of its own', async () => {
    answer({ 'post /projects/p-1/tasks': added(task({ id: 't-2', parent_id: 't-1' })) });
    await startApp('/projects/p-1/tasks/new?parentId=t-1');
    expect(await screen.findByText('Draw the panels')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Part of the work/ })).not.toBeOnTheScreen();
    await type(/^What is to be done/, 'Draw panel A');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', '/projects/p-1/tasks')).toHaveLength(1));
    expect(sent('post', '/projects/p-1/tasks')).toMatchObject({
      parent_id: 't-1',
      element_id: null,
    });
  });

  it('changes one with its version, and keeps what it waits for', async () => {
    const before = task({
      depends_on: [{ id: 't-7', task_no: 7, title: 'Survey the site', status: 'done' }],
    });
    answer({ [`get ${ONE}`]: ok(before), [`patch ${ONE}`]: ok(before) });
    await startApp('/projects/tasks/t-1/edit');
    await type(/^What is to be done/, 'Draw all the panels');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', ONE)).toHaveLength(1));
    expect(sent('patch', ONE)).toMatchObject({
      version: 2,
      title: 'Draw all the panels',
      assignee_ids: ['e-lina'],
      depends_on_ids: ['t-7'],
    });
  });

  it('keeps whoever left the project, when it is given to another too', async () => {
    const both = {
      'get /projects/p-1/members': ok({ items: [member({ id: 'm-2', employee: OMAR })] }),
      [`patch ${ONE}`]: ok(task()),
    };
    answer(both);
    await startApp('/projects/tasks/t-1/edit');
    await press(/^Given to.*Lina/);
    await press(/^Omar/);
    await press('Done');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', ONE)).toHaveLength(1));
    expect(sent('patch', ONE)).toMatchObject({ assignee_ids: ['e-omar', 'e-lina'] });
  });

  it('is closed to whoever does not plan', async () => {
    answer({}, MEMBER);
    await startApp('/projects/p-1/tasks/new');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
  });
});

describe('a milestone', () => {
  const URL = '/projects/p-1/milestones/ms-1';

  it('is recorded as reached, with its version', async () => {
    confirmed();
    const reached = milestone({ reached_on: '2026-12-20', version: 2 });
    answer({
      [`post ${URL}/actions/reach`]: ok({ items: [reached], contract_payments: [PAYMENT] }),
    });
    await startApp(URL);
    await press('Record as reached');
    await waitFor(() => expect(requestsTo('post', `${URL}/actions/reach`)).toHaveLength(1));
    expect(sent('post', `${URL}/actions/reach`)).toEqual({ version: 1 });
  });

  it('changes no more once reached, but can be reopened', async () => {
    const reached = milestone({ reached_on: '2026-12-19' });
    answer({
      'get /projects/p-1/milestones': ok({ items: [reached], contract_payments: [PAYMENT] }),
    });
    await startApp(URL);
    expect(await button('Reopen')).toBeOnTheScreen();
    expect(offered('Save', 'Delete', 'Record as reached')).toEqual([]);
  });

  it('takes a payment of the contract', async () => {
    answer({
      [`patch ${URL}`]: ok({
        items: [milestone({ contract_milestone_id: 'pay-1' })],
        contract_payments: [PAYMENT],
      }),
    });
    await startApp(URL);
    await choose(/^Payment of the contract/, /^On approval of the panels/);
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', URL)).toHaveLength(1));
    expect(sent('patch', URL)).toEqual({
      version: 1,
      name: 'Panels approved',
      due_on: '2027-01-10',
      contract_milestone_id: 'pay-1',
    });
  });
});

describe('the parts of the work', () => {
  it('stand under each other, and open for whoever plans', async () => {
    answer();
    const router = await startApp('/projects/p-1/structure');
    await press(/^Design/);
    await waitFor(() => expect(router.getPathname()).toBe('/projects/p-1/structure/w-1'));
  });

  it('only show to others', async () => {
    answer({ 'get /projects/p-1': ok(project({ can_plan: false })) }, MEMBER);
    await startApp('/projects/p-1/structure');
    expect(await screen.findByText('Design')).toBeOnTheScreen();
    expect(offered('New part')).toEqual([]);
  });

  it('take a new one under another', async () => {
    const url = '/projects/p-1/wbs';
    const cables = part({ id: 'w-4', code: '2.1', name: 'Cables', parent_id: 'w-3' });
    answer({ [`post ${url}`]: added({ items: [part(), DRAWINGS, SITE, cables] }) });
    await startApp('/projects/p-1/structure/new');
    await type(/^Name/, 'Cables');
    await choose(/^Under/, /^2 Site work/);
    await press('Save');
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({ name: 'Cables', parent_id: 'w-3' });
  });
});
