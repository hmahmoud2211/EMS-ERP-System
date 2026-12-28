import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { listedTask, milestone, PLAN_ROUTES, PLANNER, task, tasksOf } from './planFixtures';
import { answerProjects, asked, button, press, sent } from './projectsApp';
import { MEMBER, NOW, ok, project } from './projectsFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers({ now: NOW });
});
afterEach(settleApp);

const PLAN = '/projects/p-1/plan';
const TASKS = '/project-tasks';
const WORKING = listedTask({
  id: 't-2',
  task_no: 2,
  title: 'Wire the pumps',
  status: 'in_progress',
});
const answer = (routes = {}, grants: Record<string, string> = PLANNER) =>
  answerProjects({ ...PLAN_ROUTES, ...routes }, grants);
// A read that failed is tried again before its error shows.
const giveUp = () => act(async () => jest.advanceTimersByTimeAsync(20_000));
const tab = async (name: string) => fireEvent.press(await screen.findByRole('tab', { name }));

describe('the task list', () => {
  it('opens from the project, and a task from it', async () => {
    answer();
    const router = await startApp('/projects/p-1');
    await press(/^Tasks, timeline, and milestones/);
    await press(/^Draw the panels.*Task 1.*Lina \(synthetic\).*Due.*To do/);
    expect(asked(TASKS)).toMatchObject({ project_id: 'p-1' });
    await waitFor(() => expect(router.getPathname()).toBe('/projects/tasks/t-1'));
  });

  it('narrows to a status', async () => {
    answer({ 'get /project-tasks': tasksOf(listedTask(), WORKING) });
    await startApp(PLAN);
    await fireEvent.press(await screen.findByRole('radio', { name: /In progress/ }));
    await waitFor(() => expect(asked(TASKS)).toMatchObject({ status: 'in_progress' }));
    expect(await button(/^Wire the pumps/)).toBeOnTheScreen();
    await waitFor(() =>
      expect(screen.queryByRole('button', { name: /^Draw the panels/ })).not.toBeOnTheScreen(),
    );
  });

  it('says so without any, and offers a new one only to whoever plans', async () => {
    answer({
      'get /project-tasks': page([]),
      'get /projects/p-1': ok(project({ can_plan: false })),
    });
    await startApp(PLAN);
    expect(await screen.findByText('No tasks yet')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'New task' })).not.toBeOnTheScreen();
  });

  it('offers nothing new in a closed project', async () => {
    answer({ 'get /projects/p-1': ok(project({ status: 'closed' })) });
    await startApp(PLAN);
    expect(await button(/^Draw the panels/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'New task' })).not.toBeOnTheScreen();
  });

  it('is closed without projects.view, and asks the API nothing', async () => {
    answer({}, { 'crm.view': 'own' });
    await startApp(PLAN);
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', TASKS)).toEqual([]);
  });
});

describe('the board', () => {
  it('has a column for each status, and moves a task on through its form', async () => {
    answer({ 'get /project-tasks': tasksOf(listedTask(), WORKING) });
    const router = await startApp(PLAN);
    await tab('Board');
    for (const name of [/^To do/, /^In progress/, /^Blocked/, /^Done/]) {
      expect(await screen.findByRole('header', { name })).toBeOnTheScreen();
    }
    await press('Move Draw the panels');
    await press('Start');
    await waitFor(() => expect(router.getPathname()).toBe('/projects/tasks/t-1/step'));
  });

  it('lets a blocked one go on at once', async () => {
    const blocked = listedTask({ status: 'blocked', version: 5 });
    answer({
      'get /project-tasks': tasksOf(blocked),
      'post /project-tasks/t-1/actions/unblock': ok(task({ status: 'in_progress' })),
    });
    await startApp(PLAN);
    await tab('Board');
    await press('Move Draw the panels');
    await press('It can go on');
    const url = '/project-tasks/t-1/actions/unblock';
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({ version: 5 });
  });

  it('moves nothing for whoever does not plan', async () => {
    answer({ 'get /projects/p-1': ok(project({ can_plan: false })) }, MEMBER);
    await startApp(PLAN);
    await tab('Board');
    expect(await button(/^Draw the panels/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Move/ })).not.toBeOnTheScreen();
  });

  it('shows the error of a column, and asks again', async () => {
    answer({ 'get /project-tasks': { status: 500 } });
    await startApp(PLAN);
    await tab('Board');
    await giveUp();
    expect((await screen.findAllByRole('button', { name: 'Try again' })).length).toBeGreaterThan(0);
    expect(screen.queryByText('None')).not.toBeOnTheScreen();
  });
});

describe('the timeline', () => {
  it('goes into a part and back', async () => {
    answer({
      'get /project-tasks': tasksOf(
        listedTask({ element_id: 'w-1' }),
        listedTask({ id: 't-3', title: 'Hand over', starts_on: null, due_on: null }),
      ),
    });
    await startApp(PLAN);
    await tab('Timeline');
    expect(await screen.findByText(/^The full width is/)).toBeOnTheScreen();
    expect(screen.getByText('Milestone: Panels approved')).toBeOnTheScreen();
    expect(await button(/^Hand over.*No days planned/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Draw the panels/ })).not.toBeOnTheScreen();
    await press(/^1 Design/);
    expect(await button(/^Draw the panels/)).toBeOnTheScreen();
    expect(await button(/^1\.1 Drawings/)).toBeOnTheScreen();
    await press(/Back to the level above/);
    expect(await button(/^2 Site work/)).toBeOnTheScreen();
  });

  it('shows the error when a part of it fails, and never an empty plan', async () => {
    answer({ 'get /projects/p-1/wbs': { status: 500 } });
    await startApp(PLAN);
    await tab('Timeline');
    await giveUp();
    expect(await button('Try again')).toBeOnTheScreen();
    expect(screen.queryByText('Nothing is planned yet')).not.toBeOnTheScreen();
  });
});

describe('the milestones', () => {
  it("stand beside the contract's payments", async () => {
    answer({
      'get /projects/p-1/milestones': ok({
        items: [milestone({ contract_milestone_id: 'pay-1' })],
        contract_payments: [
          {
            id: 'pay-1',
            title: 'On approval of the panels',
            due_on: null,
            amount: { amount: '250000.0000', currency: 'EGP' },
          },
        ],
      }),
    });
    const router = await startApp(PLAN);
    await tab('Milestones');
    expect(await screen.findByText(/EGP\s?250,000/)).toBeOnTheScreen();
    expect(screen.getByText('Waits for: Panels approved')).toBeOnTheScreen();
    await press(/^Panels approved/);
    await waitFor(() => expect(router.getPathname()).toBe('/projects/p-1/milestones/ms-1'));
  });
});

describe('my tasks', () => {
  it('open from the projects, those left to do first', async () => {
    answer({}, MEMBER);
    const router = await startApp('/projects');
    await press(/^My tasks/);
    await waitFor(() => expect(router.getPathname()).toBe('/projects/tasks'));
    expect(await button(/^Draw the panels.*Pump station SCADA/)).toBeOnTheScreen();
    expect(asked('/project-tasks/mine')).toMatchObject({
      status: ['todo', 'in_progress', 'blocked'],
    });
    await fireEvent.press(await screen.findByRole('radio', { name: /Done/ }));
    await waitFor(() => expect(asked('/project-tasks/mine')).toMatchObject({ status: 'done' }));
  });
});
