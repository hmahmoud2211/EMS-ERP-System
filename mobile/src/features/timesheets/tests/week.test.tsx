import { onlineManager } from '@tanstack/react-query';
import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { router as navigation } from 'expo-router';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import type { OwnWeek } from '../api/timesheetsApi';
import {
  CENTER,
  DESIGN,
  entry,
  MANAGER_GRANTS,
  MONDAY,
  NOW,
  ownWeek,
  sheet,
  SITE,
  SUNDAY,
  TODAY,
  WEEK,
  weekServer,
  worker,
} from './timesheetFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const HERE = `/timesheets/weeks/${SUNDAY}`;
const WEEK_BEFORE = '/me/timesheet-weeks/2026-12-06';
const EARLIER_DAYS = { starts_on: '2026-12-06', ends_on: '2026-12-12' };
const EARLIER: OwnWeek = { ...ownWeek(), ...EARLIER_DAYS };
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const sent = () =>
  requestsTo('put', WEEK).map(({ data }) => JSON.parse(String(data)) as Record<string, unknown>);
const button = (name: string | RegExp) => screen.findByRole('button', { name });
const press = async (name: string | RegExp) => fireEvent.press(await button(name));
const write = async (label: string | RegExp, text: string) =>
  fireEvent.changeText(await screen.findByLabelText(label), text);
const choose = async (field: string | RegExp, option: string | RegExp) => {
  await press(field);
  await press(option);
};
const connect = (online: boolean) => act(async () => onlineManager.setOnline(online));

function weekApi(
  server = weekServer(),
  routes: Record<string, MockAnswer | MockHandler> = {},
  bootstrap = worker(),
) {
  return apiRoutes(
    { ...server.routes, 'get /activity-codes': page([DESIGN, SITE]), ...routes },
    { '/me/bootstrap': bootstrap },
  );
}

beforeEach(async () => {
  await resetApp();
  onlineManager.setOnline(true);
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers({ now: NOW });
});

afterEach(async () => {
  onlineManager.setOnline(true);
  await settleApp();
  jest.restoreAllMocks();
});

describe("one's own week", () => {
  it('opens from Work, and takes the first entry on its day', async () => {
    answerApi(weekApi());
    const router = await startApp('/work');
    await press('Timesheets');
    expect(await screen.findByText('0 min in all')).toBeOnTheScreen();
    await press('Add time');
    await waitFor(() => expect(router.getPathname()).toBe(`${HERE}/entries/new`));
    // Today is chosen already, and the days to come can't be.
    await press('Day, required: Wed, 16 Dec 2026');
    expect(screen.queryByRole('button', { name: 'Thu, 17 Dec 2026' })).toBeNull();
    await press('Sun, 13 Dec 2026');
    await choose(/^Activity/, /^Design/);
    await write('Hours', '7');
    await write('Minutes', '30');
    await write('What was done', 'Panel drawings');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/timesheets'));
    expect(sent()).toEqual([
      {
        version: null,
        entries: [
          {
            work_date: SUNDAY,
            activity_code_id: DESIGN.id,
            cost_center_id: null,
            minutes: 450,
            note: 'Panel drawings',
          },
        ],
      },
    ]);
    expect(await screen.findByText('7 h 30 min in all')).toBeOnTheScreen();
    expect(screen.getByText('The week is saved.')).toBeOnTheScreen();
  });

  it('shows each day, what it went into, and how long they were at work', async () => {
    const days = [
      { date: SUNDAY, attendance: { worked_minutes: 470 } },
      { date: MONDAY, attendance: { worked_minutes: 0 } },
      { date: TODAY, attendance: null },
    ];
    const entries = [entry({ note: 'Panels' }), entry({ minutes: 30, cost_center: null })];
    answerApi(
      weekApi(weekServer(ownWeek(sheet({ entries }))), {
        'get /me/attendance-days': ok({ days }),
      }),
    );
    const router = await startApp(`/timesheets/weeks/${TODAY}`);
    expect(await screen.findByText('13 Dec 2026 – 19 Dec 2026')).toBeOnTheScreen();
    expect(screen.getByText('8 h in all')).toBeOnTheScreen();
    expect(screen.getByText('Sun, 13 Dec 2026 · 8 h')).toBeOnTheScreen();
    expect(await button(/^Design.*Engineering · Panels/)).toBeOnTheScreen();
    expect(await screen.findByText('At work: 7 h 50 min')).toBeOnTheScreen();
    expect(screen.getAllByText(/^At work/)).toHaveLength(1);
    // The days to come have nothing to say yet.
    expect(screen.getByText('Wed, 16 Dec 2026')).toBeOnTheScreen();
    expect(screen.queryByText(/17 Dec/)).toBeNull();
    expect(requestsTo('get', '/me/attendance-days')[0]?.params).toMatchObject({
      start_date: SUNDAY,
      end_date: '2026-12-19',
    });
    await press('Add time on Mon, 14 Dec 2026');
    await waitFor(() => expect(router.getPathname()).toBe(`${HERE}/entries/new`));
    expect(await button('Day, required: Mon, 14 Dec 2026')).toBeOnTheScreen();
  });

  it('goes to the weeks before it, not to one to come', async () => {
    const before = { ...ownWeek(), starts_on: '2026-12-06', ends_on: '2026-12-12' };
    answerApi(weekApi(weekServer(), { 'get /me/timesheet-weeks/2026-12-06': ok(before) }));
    await startApp(HERE);
    expect(await button('The week before')).toBeEnabled();
    expect(screen.getByRole('button', { name: 'The week after' })).toBeDisabled();
    await press('The week before');
    expect(await screen.findByText('6 Dec 2026 – 12 Dec 2026')).toBeOnTheScreen();
    expect(await button('Add time on Sat, 12 Dec 2026')).toBeOnTheScreen();
    await press('The week after');
    expect(await screen.findByText('13 Dec 2026 – 19 Dec 2026')).toBeOnTheScreen();
  });

  it('is not filled in before it is known what it has already', async () => {
    let answer = () => {};
    const slow: MockHandler = async () => {
      await new Promise<void>((resolve) => {
        answer = resolve;
      });
      return ok(EARLIER);
    };
    answerApi(weekApi(undefined, { [`get ${WEEK_BEFORE}`]: slow }));
    await startApp(HERE);
    await button('Add time on Mon, 14 Dec 2026');
    await press('The week before');
    // Which days it has is known from the other one, and nothing else.
    expect(await screen.findByText('6 Dec 2026 – 12 Dec 2026')).toBeOnTheScreen();
    await waitFor(() => expect(requestsTo('get', WEEK_BEFORE)).toHaveLength(1));
    expect(screen.queryByRole('button', { name: /^Add time/ })).toBeNull();
    await act(async () => answer());
    expect(await button('Add time on Sun, 6 Dec 2026')).toBeOnTheScreen();
  });

  it.each([
    ['of another one that is over', `get ${WEEK_BEFORE}`, '7 h 30 min in all'],
    ['it is, read by its first day', `get ${WEEK}`, '0 min in all'],
  ])('shows on the module’s page only what was saved %s', async (_, path, shown) => {
    // After the save nothing can be read again: what is shown is what the answer said.
    const refused = { status: 400, data: envelope('bad_request') };
    const server = weekServer(path.endsWith(SUNDAY) ? ownWeek() : ownWeek(sheet()));
    const once = (answer: OwnWeek): MockHandler => {
      let asked = 0;
      return () => (asked++ === 0 ? ok(answer) : refused);
    };
    const saved = ownWeek(sheet({ entries: [entry({ minutes: 60 })] }));
    const isBefore = path.endsWith(EARLIER.starts_on);
    const now = isBefore ? ownWeek(sheet()) : ownWeek();
    answerApi(
      weekApi(server, {
        [`get /me/timesheet-weeks/${TODAY}`]: once(now),
        [`get ${WEEK}`]: once(now),
        [`get ${WEEK_BEFORE}`]: once(EARLIER),
        [`put ${WEEK}`]: ok(saved),
        [`put ${WEEK_BEFORE}`]: ok({ ...saved, ...EARLIER_DAYS }),
      }),
    );
    await startApp('/timesheets');
    expect(await screen.findByText(shown)).toBeOnTheScreen();
    await press('Open the week');
    if (isBefore) await press('The week before');
    await press(isBefore ? 'Add time on Mon, 7 Dec 2026' : 'Add time on Mon, 14 Dec 2026');
    await choose(/^Activity/, /^Design/);
    await write('Hours', '1');
    await press('Save');
    expect(await screen.findByText('1 h in all')).toBeOnTheScreen();
    await act(async () => navigation.dismissTo('/timesheets'));
    expect(await screen.findByText(isBefore ? shown : '1 h in all')).toBeOnTheScreen();
  });

  it('takes no time from the module’s page once it is closed', async () => {
    const closed = ownWeek(sheet({ status: 'approved' }), false);
    answerApi(weekApi(weekServer(closed)));
    await startApp('/timesheets');
    expect(await screen.findByText('7 h 30 min in all')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Add time' })).toBeNull();
  });

  it('is only read while somebody decides, or once it is approved', async () => {
    const waiting = sheet({ status: 'in_review', number: 'TSH-2026-00001' });
    answerApi(weekApi(weekServer(ownWeek(waiting, false))));
    await startApp(HERE);
    expect(await screen.findByText('In review')).toBeOnTheScreen();
    expect(screen.getByText(/TSH-2026-00001/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Design/ })).toBeNull();
    expect(screen.queryByRole('button', { name: /^Add time/ })).toBeNull();
    expect(screen.getAllByText('Nothing yet')).toHaveLength(3);
    expect(screen.queryByRole('button', { name: 'Send for approval' })).toBeNull();
  });

  it('is nobody’s without an employee', async () => {
    const none = { status: 404, data: envelope('not_found') };
    const routes = { [`get /me/timesheet-weeks/${TODAY}`]: none };
    answerApi(weekApi(weekServer(), routes));
    await startApp('/timesheets');
    expect(await screen.findByText('No timesheet of your own')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Add time' })).toBeNull();
  });

  it('has nothing to compare with without attendance', async () => {
    answerApi(weekApi(weekServer(ownWeek(sheet())), {}, worker({}, ['attendance'])));
    await startApp(HERE);
    expect(await screen.findByText('Sun, 13 Dec 2026 · 7 h 30 min')).toBeOnTheScreen();
    expect(requestsTo('get', '/me/attendance-days')).toHaveLength(0);
  });

  it('needs the module', async () => {
    answerApi(weekApi(weekServer(), {}, worker({}, ['timesheets'])));
    await startApp(HERE);
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', WEEK)).toHaveLength(0);
  });
});

describe('an entry', () => {
  const two = () =>
    weekServer(
      ownWeek(
        sheet({ entries: [entry({ note: 'Panels' }), entry({ minutes: 30, note: 'Call' })] }),
      ),
    );

  it('is changed, with the rest of the week sent as it was', async () => {
    answerApi(weekApi(two()));
    const router = await startApp(HERE);
    await press(/^Design.*Call/);
    await waitFor(() => expect(router.getPathname()).toBe(`${HERE}/entries/2`));
    expect((await screen.findByLabelText('Minutes')).props.value).toBe('30');
    // Cost centers are for whoever sees the organization's.
    expect(screen.queryByRole('button', { name: /^Cost center/ })).toBeNull();
    await choose(/^Activity/, /^Site visit/);
    await write('Hours', '1');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe(HERE));
    expect(sent()).toEqual([
      {
        version: 3,
        entries: [
          expect.objectContaining({ activity_code_id: DESIGN.id, minutes: 450, note: 'Panels' }),
          {
            work_date: SUNDAY,
            activity_code_id: SITE.id,
            cost_center_id: CENTER.id,
            minutes: 90,
            note: 'Call',
          },
        ],
      },
    ]);
    expect(await screen.findByText('9 h in all')).toBeOnTheScreen();
  });

  it('is removed once that is confirmed', async () => {
    answerApi(weekApi(two()));
    const router = await startApp(HERE);
    await press(/^Design.*Panels/);
    const alert = confirmWith('Cancel');
    await press('Remove');
    expect(alert).toHaveBeenCalledTimes(1);
    expect(sent()).toHaveLength(0);
    confirmWith('Remove');
    await press('Remove');
    await waitFor(() => expect(router.getPathname()).toBe(HERE));
    expect(sent()[0]?.entries).toEqual([expect.objectContaining({ note: 'Call' })]);
  });

  it('needs an activity and a length, and a day has no more than 24 hours', async () => {
    answerApi(weekApi(two()));
    await startApp(`${HERE}/entries/new?date=${SUNDAY}`);
    await button('Day, required: Sun, 13 Dec 2026');
    await press('Save');
    expect(await screen.findByText('Enter how long.')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Remove' })).toBeNull();
    await write('Hours', '16');
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await choose(/^Activity/, /^Design/);
    await write('Minutes', '1');
    await press('Save');
    expect(await screen.findByText('Only 16 h of that day are left.')).toBeOnTheScreen();
    expect(sent()).toHaveLength(0);
    await write('Minutes', '0');
    await press('Save');
    await waitFor(() => expect(sent()).toHaveLength(1));
  });

  it('leaves its own time out when the day is counted', async () => {
    answerApi(weekApi(two()));
    await startApp(`${HERE}/entries/1`);
    await write('Hours', '23');
    await write('Minutes', '31');
    await press('Save');
    expect(await screen.findByText('Only 23 h 30 min of that day are left.')).toBeOnTheScreen();
    await write('Minutes', '30');
    await press('Save');
    await waitFor(() => expect(sent()).toHaveLength(1));
  });

  it('is of the last day of a week that is over, and of an activity in use', async () => {
    answerApi(weekApi(undefined, { [`get ${WEEK_BEFORE}`]: ok(EARLIER) }));
    await startApp(`/timesheets/weeks/${EARLIER.starts_on}/entries/new`);
    expect(await button('Day, required: Sat, 12 Dec 2026')).toBeOnTheScreen();
    expect(requestsTo('get', '/activity-codes')[0]?.params).toMatchObject({ status: 'active' });
  });

  it('is charged to another cost center by whoever sees them', async () => {
    const centers = page([CENTER, { ...CENTER, id: 'cc-2', code: 'OPS', name_en: 'Operations' }]);
    const routes = { 'get /cost-centers': centers };
    answerApi(weekApi(two(), routes, worker(MANAGER_GRANTS)));
    await startApp(`${HERE}/entries/1`);
    await press('Cost center: Engineering');
    await press(/^Operations/);
    await press('Save');
    await waitFor(() => expect(sent()).toHaveLength(1));
    expect(sent()[0]?.entries).toContainEqual(expect.objectContaining({ cost_center_id: 'cc-2' }));
  });

  it('keeps an activity that can no longer be chosen', async () => {
    answerApi(weekApi(two(), { 'get /activity-codes': page([SITE]) }));
    await startApp(`${HERE}/entries/1`);
    expect(await button('Activity, required: Design')).toBeOnTheScreen();
    await write('Hours', '6');
    await press('Save');
    await waitFor(() => expect(sent()).toHaveLength(1));
    expect(sent()[0]?.entries).toContainEqual(
      expect.objectContaining({ activity_code_id: DESIGN.id, minutes: 390 }),
    );
  });

  it('shows what the API says about its own fields', async () => {
    const refused = {
      status: 422,
      data: envelope('validation_error', 'Check the fields.', [
        {
          field: 'entries.2.work_date',
          code: 'out_of_range',
          message: 'Choose a day up to 16 December.',
          params: {},
        },
      ]),
    };
    answerApi(weekApi(two(), { [`put ${WEEK}`]: refused }));
    const router = await startApp(`${HERE}/entries/new?date=${MONDAY}`);
    await button('Day, required: Mon, 14 Dec 2026');
    await choose(/^Activity/, /^Design/);
    await write('Hours', '2');
    await press('Save');
    await waitFor(() => expect(sent()).toHaveLength(1));
    expect(await screen.findByText('Choose a day up to 16 December.')).toBeOnTheScreen();
    expect(router.getPathname()).toBe(`${HERE}/entries/new`);
    // Nothing is kept of what was refused.
    await connect(false);
    expect(screen.queryByText('Kept on this device')).toBeNull();
  });

  it('is not added to a week that changed elsewhere until that is seen', async () => {
    const server = two();
    answerApi(weekApi(server));
    const router = await startApp(HERE);
    await press(/^Design.*Call/);
    await button('Remove');
    server.change(ownWeek(sheet({ version: 4, entries: [entry({ note: 'Panels' })] })));
    confirmWith('Remove');
    await press('Remove');
    expect(await screen.findByText('It was changed meanwhile.')).toBeOnTheScreen();
    expect(router.getPathname()).toBe(`${HERE}/entries/2`);
    // The week was read again, without the one that was opened.
    await waitFor(() => expect(requestsTo('get', WEEK).length).toBeGreaterThan(1));
    await press('Remove');
    expect(await screen.findByText('This time is no longer in the week.')).toBeOnTheScreen();
    await waitFor(() => expect(router.getPathname()).toBe(HERE));
    expect(sent()).toHaveLength(1);
  });

  it.each([
    [`${HERE}/entries/9`, two, page([DESIGN]), 'This time is no longer in the week.'],
    [
      `${HERE}/entries/1`,
      () => weekServer(ownWeek(sheet({ status: 'approved' }), false)),
      page([DESIGN]),
      "This week can't be changed now.",
    ],
    [`${HERE}/entries/new`, two, page([]), /There is no activity to choose yet/],
  ])('says why there is nothing to do: %s', async (url, server, activities, problem) => {
    answerApi(weekApi(server(), { 'get /activity-codes': activities }));
    await startApp(url);
    expect(await screen.findByText(problem)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Save' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Remove' })).toBeNull();
  });
});

describe('without a network', () => {
  const add = async (activity: RegExp, hours: string) => {
    await press('Add time on Mon, 14 Dec 2026');
    await choose(/^Activity/, activity);
    await write('Hours', hours);
    await press('Save');
  };

  it('keeps the week on the device, and sends the last of it only', async () => {
    const server = weekServer(ownWeek(sheet()));
    answerApi(weekApi(server));
    await startApp(HERE);
    await button('Add time on Mon, 14 Dec 2026');
    expect(await button('Send for approval')).toBeOnTheScreen();
    // The activities were read before, as the device keeps them.
    await press('Add time on Mon, 14 Dec 2026');
    await button(/^Activity/);
    await act(async () => navigation.back());

    await connect(false);
    await add(/^Design/, '3');
    expect(await screen.findByText('10 h 30 min in all')).toBeOnTheScreen();
    expect(screen.getByText('Kept on this device')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Send for approval' })).toBeNull();
    await add(/^Site visit/, '2');
    expect(await screen.findByText('12 h 30 min in all')).toBeOnTheScreen();
    expect(sent()).toHaveLength(0);

    await connect(true);
    await waitFor(() => expect(sent()).toHaveLength(1));
    expect(sent()[0]).toMatchObject({
      version: 3,
      entries: [{ minutes: 450 }, { minutes: 180 }, { minutes: 120, activity_code_id: SITE.id }],
    });
    await waitFor(() => expect(screen.queryByText('Kept on this device')).toBeNull());
    expect(screen.getByText('12 h 30 min in all')).toBeOnTheScreen();
    expect(await button('Send for approval')).toBeOnTheScreen();
  });

  it('fills in a week that this device never read', async () => {
    answerApi(weekApi());
    await startApp(HERE);
    await button('Add time on Mon, 14 Dec 2026');
    await connect(false);
    await press('The week before');
    expect(await screen.findByText('6 Dec 2026 – 12 Dec 2026')).toBeOnTheScreen();
    expect(await button('Add time on Sun, 6 Dec 2026')).toBeOnTheScreen();
    expect(screen.getByText('0 min in all')).toBeOnTheScreen();
  });

  it('does the same while only the API is out of reach', async () => {
    answerApi(weekApi(undefined, { [`get ${WEEK_BEFORE}`]: () => 'network-error' }));
    await startApp(HERE);
    await button('Add time on Mon, 14 Dec 2026');
    await press('The week before');
    const add = { name: 'Add time on Sun, 6 Dec 2026' };
    expect(await screen.findByRole('button', add, { timeout: 20_000 })).toBeOnTheScreen();
  });

  it('asks before anything else when the week was changed elsewhere meanwhile', async () => {
    const server = weekServer(ownWeek(sheet()));
    answerApi(weekApi(server));
    const router = await startApp(HERE);
    await press('Add time on Mon, 14 Dec 2026');
    await button(/^Activity/);
    await act(async () => navigation.back());
    await connect(false);
    await add(/^Design/, '3');
    expect(await screen.findByText('Kept on this device')).toBeOnTheScreen();
    server.change(ownWeek(sheet({ version: 9, entries: [entry({ minutes: 60 })] })));
    await connect(true);
    expect(await screen.findByText('This week was changed elsewhere')).toBeOnTheScreen();
    expect(await screen.findByText('1 h in all')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Add time/ })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Send for approval' })).toBeNull();
    await press('Decide');
    await waitFor(() => expect(router.getPathname()).toBe('/sync'));
    expect(await screen.findByText(/A week's hours/)).toBeOnTheScreen();
    expect(screen.getByText('13 Dec 2026')).toBeOnTheScreen();
  });
});
