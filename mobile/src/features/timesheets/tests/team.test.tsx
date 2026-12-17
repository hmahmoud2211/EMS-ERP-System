import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import {
  DESIGN,
  MANAGER_GRANTS,
  ME,
  NOW,
  SARA,
  SATURDAY,
  SITE,
  SUNDAY,
  TODAY,
  weekServer,
  worker,
} from './timesheetFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const ACTIVITIES = '/activity-codes';
const SETTINGS = '/timesheet-settings';
const BOARD = '/timesheet-board';
const VIEWER = { 'timesheets.view': 'department' };
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as unknown;
const button = (name: string | RegExp) => screen.findByRole('button', { name });
const press = async (name: string | RegExp) => fireEvent.press(await button(name));
const write = async (label: string | RegExp, text: string) =>
  fireEvent.changeText(await screen.findByLabelText(label), text);
const settings = (locked: boolean) => ({
  week_start: 7,
  is_locked: locked,
  current_week: { starts_on: SUNDAY, ends_on: SATURDAY },
});
const asked = () => requestsTo('get', BOARD).at(-1)?.params as unknown;

function teamApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  grants: Record<string, string> = MANAGER_GRANTS,
) {
  const summary = { id: 's-7', number: 'TSH-2026-00007', status: 'approved', minutes: 2400 };
  return apiRoutes(
    {
      ...weekServer().routes,
      [`get ${BOARD}`]: page([
        { employee: SARA, timesheet: summary },
        { employee: ME, timesheet: null },
      ]),
      [`get ${ACTIVITIES}`]: page([DESIGN, { ...SITE, status: 'inactive' }]),
      [`get ${ACTIVITIES}/a-design`]: ok(DESIGN),
      [`get ${SETTINGS}`]: ok(settings(false)),
      'get /departments': page([]),
      ...routes,
    },
    { '/me/bootstrap': worker(grants) },
  );
}

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers({ now: NOW });
});

afterEach(async () => {
  await settleApp();
  jest.restoreAllMocks();
});

describe('the hub', () => {
  it.each([
    [{}, []],
    [VIEWER, ['Who has sent theirs', 'Activities', 'Weeks']],
  ])('offers what may be seen with %j', async (grants, offered) => {
    answerApi(teamApi({}, grants));
    await startApp('/timesheets');
    await button('Timesheets');
    const names = ['Who has sent theirs', 'Activities', 'Weeks'];
    expect(names.filter((name) => screen.queryByRole('button', { name }))).toEqual(offered);
  });

  it('is the team’s alone for somebody without a week of their own', async () => {
    const none = { status: 404, data: envelope('not_found') };
    answerApi(teamApi({ [`get /me/timesheet-weeks/${TODAY}`]: none }));
    await startApp('/timesheets');
    expect(await button('Who has sent theirs')).toBeOnTheScreen();
    await waitFor(() => expect(screen.queryByText('My weeks')).toBeNull());
    expect(screen.queryByText('This week')).toBeNull();
    expect(screen.queryByText('No timesheet of your own')).toBeNull();
    await press('Timesheets');
    // With nothing of their own, the list is everybody's.
    await waitFor(() => expect(requestsTo('get', '/timesheets').length).toBeGreaterThan(0));
    expect(screen.queryByRole('tab')).toBeNull();
  });
});

describe('who has sent theirs', () => {
  it('opens on the week that has ended, and goes to others', async () => {
    answerApi(teamApi());
    const router = await startApp('/timesheets/board');
    expect(await screen.findByText('6 Dec 2026 – 12 Dec 2026')).toBeOnTheScreen();
    expect(asked()).toMatchObject({ date: '2026-12-06', missing: false });
    expect(await button(/^Sara \(synthetic\)/)).toHaveTextContent(/40 h · TSH-2026-00007/);
    expect(screen.getByText('Nothing yet')).toBeOnTheScreen();
    // Somebody who entered nothing has no sheet to open.
    expect(screen.queryByRole('button', { name: /^Test User/ })).toBeNull();
    await press('The week after');
    expect(await screen.findByText('13 Dec 2026 – 19 Dec 2026')).toBeOnTheScreen();
    await waitFor(() => expect(asked()).toMatchObject({ date: SUNDAY }));
    expect(screen.getByRole('button', { name: 'The week after' })).toBeDisabled();
    await press(/^Sara/);
    await waitFor(() => expect(router.getPathname()).toBe('/timesheets/s-7'));
  });

  it('narrows to those who have not, and is searched on the server', async () => {
    answerApi(teamApi());
    await startApp('/timesheets/board');
    await button(/^Sara/);
    await fireEvent.press(screen.getByRole('radio', { name: 'Show: Not sent' }));
    await waitFor(() => expect(asked()).toMatchObject({ missing: true }));
    await write('Search employees', 'test');
    await waitFor(() => expect(asked()).toMatchObject({ missing: true, q: 'test' }));
  });

  it('is narrowed to a department', async () => {
    const department = { id: 'd-1', code: 'ENG', name_en: 'Engineering', name_ar: null };
    answerApi(teamApi({ 'get /departments': page([department]) }));
    await startApp('/timesheets/board');
    await press('Department: All departments');
    await press(/^Engineering/);
    await waitFor(() => expect(asked()).toMatchObject({ department_id: 'd-1' }));
  });

  it('says what went wrong with the settings it starts from', async () => {
    const broken = { status: 400, data: envelope('bad_request', 'It broke.') };
    answerApi(teamApi({ [`get ${SETTINGS}`]: broken }));
    await startApp('/timesheets/board');
    await waitFor(() => expect(requestsTo('get', SETTINGS).length).toBeGreaterThan(0));
    expect(await screen.findByText('It broke.')).toBeOnTheScreen();
    expect(requestsTo('get', BOARD)).toHaveLength(0);
  });
});

describe('without the grant', () => {
  it.each([
    ['/timesheets/board', BOARD],
    ['/timesheets/settings', SETTINGS],
    ['/timesheets/activities', ACTIVITIES],
  ])('%s is closed, and asks for nothing', async (url, endpoint) => {
    answerApi(teamApi({}, {}));
    await startApp(url);
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', endpoint)).toHaveLength(0);
  });
});

describe('activities', () => {
  it('are listed, and only read without the grant to change them', async () => {
    answerApi(teamApi({}, VIEWER));
    await startApp('/timesheets/activities');
    expect(await screen.findByText('Design')).toBeOnTheScreen();
    expect(screen.getByText('SITE')).toBeOnTheScreen();
    expect(screen.getByText('Inactive')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Design/ })).toBeNull();
    expect(screen.queryByRole('button', { name: 'New activity' })).toBeNull();
  });

  it('are added', async () => {
    answerApi(teamApi({ [`post ${ACTIVITIES}`]: { status: 201, data: DESIGN } }));
    const router = await startApp('/timesheets/activities');
    await press('New activity');
    await press('Save');
    expect((await screen.findAllByText('Fill in this field.')).length).toBeGreaterThan(0);
    await write(/^Code/, 'DESIGN');
    await write(/^Name in English/, 'Design');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/timesheets/activities'));
    expect(sent('post', ACTIVITIES)).toEqual({ code: 'DESIGN', name_en: 'Design', name_ar: null });
  });

  it('are changed, closed, and deleted', async () => {
    const one = `${ACTIVITIES}/a-design`;
    answerApi(
      teamApi({
        [`patch ${one}`]: ok(DESIGN),
        [`post ${one}/actions/deactivate`]: ok({ ...DESIGN, status: 'inactive' }),
        [`delete ${one}`]: { status: 204 },
      }),
    );
    const router = await startApp('/timesheets/activities');
    await press(/^Design/);
    await waitFor(() => expect(router.getPathname()).toBe('/timesheets/activities/a-design'));
    expect((await screen.findByLabelText(/^Name in Arabic/)).props.value).toBe('تصميم');
    await write(/^Name in English/, 'Drawings');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/timesheets/activities'));
    expect(sent('patch', one)).toMatchObject({ version: 2, name_en: 'Drawings' });

    await press(/^Design/);
    confirmWith('Deactivate');
    await press('Deactivate');
    await waitFor(() => expect(requestsTo('post', `${one}/actions/deactivate`)).toHaveLength(1));
    confirmWith('Delete');
    await press('Delete');
    await waitFor(() => expect(requestsTo('delete', one)).toHaveLength(1));
    await waitFor(() => expect(router.getPathname()).toBe('/timesheets/activities'));
  });
});

describe('the weeks', () => {
  it('begin on the day that is chosen, until there is a timesheet', async () => {
    answerApi(teamApi({ [`put ${SETTINGS}`]: ok({ ...settings(false), week_start: 1 }) }));
    await startApp('/timesheets/settings');
    expect(await screen.findByText('13 Dec 2026 – 19 Dec 2026')).toBeOnTheScreen();
    expect(screen.getByText("It can't be changed once there is a timesheet.")).toBeOnTheScreen();
    await press('A week begins on, required: Sunday');
    await press('Monday');
    await press('Save');
    await waitFor(() => expect(sent('put', SETTINGS)).toEqual({ week_start: 1 }));
    expect(await button('A week begins on, required: Monday')).toBeOnTheScreen();
  });

  it('are read again once they begin on another day', async () => {
    answerApi(teamApi({ [`put ${SETTINGS}`]: ok({ ...settings(false), week_start: 1 }) }));
    const router = await startApp('/timesheets');
    await press('Weeks');
    await waitFor(() => expect(router.getPathname()).toBe('/timesheets/settings'));
    await press('A week begins on, required: Sunday');
    await press('Monday');
    const week = `/me/timesheet-weeks/${TODAY}`;
    expect(requestsTo('get', week)).toHaveLength(1);
    await press('Save');
    await waitFor(() => expect(requestsTo('get', week)).toHaveLength(2));
  });

  it.each([
    ['there are timesheets', true, MANAGER_GRANTS, /there are timesheets already/],
    ['the grant is missing', false, VIEWER, /once there is a timesheet/],
  ])('are only read when %s', async (_, locked, grants, text) => {
    answerApi(teamApi({ [`get ${SETTINGS}`]: ok(settings(locked)) }, grants));
    await startApp('/timesheets/settings');
    expect(await screen.findByText(text)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Save' })).toBeNull();
    expect(screen.getByRole('button', { name: /^A week begins on/ })).toBeDisabled();
  });
});
