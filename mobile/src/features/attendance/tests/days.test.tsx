import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { queryClient } from '@/api';
import { saveSession } from '@/storage/sessionStorage';
import { usePreferencesStore } from '@/stores/preferencesStore';

import {
  BOARD,
  days,
  LATE_DAY,
  MANAGER_GRANTS,
  ME,
  NOW,
  now,
  plannedDay,
  recordedDay,
  REPORT,
  SARA,
  syntheticStay,
  TODAY,
  worker,
  YESTERDAY,
} from './attendanceFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const OWN = '/me/attendance-days';
const button = (name: string | RegExp) => screen.findByRole('button', { name });
const press = async (name: string | RegExp) => fireEvent.press(await button(name));
const params = (url: string) =>
  requestsTo('get', url).map((request) => request.params as Record<string, unknown>);

/** The days the API has, of which each request gets those it asks for. */
const between =
  (employee: typeof ME, ...all: ReturnType<typeof plannedDay>[]): MockHandler =>
  (config) => {
    const { start_date: first, end_date: last } = config.params as Record<string, string>;
    const asked = all.filter(({ date }) => date >= (first ?? '') && date <= (last ?? ''));
    return days(employee, ...asked);
  };

function attendanceApi(
  routes: Record<string, MockAnswer | MockHandler>,
  bootstrap: MockAnswer = worker(),
) {
  return apiRoutes(
    { 'get /me/attendance': { status: 200, data: now() }, ...routes },
    { '/me/bootstrap': bootstrap },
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

describe('one’s own days', () => {
  const TOMORROW = plannedDay('2026-12-17');
  const LAST_MONTH = recordedDay('2026-11-30', {
    status: 'incomplete',
    stays: [syntheticStay('2026-11-30T06:00:00Z', null)],
  });

  it('show what was recorded, the latest first, month by month', async () => {
    const all = [LAST_MONTH, LATE_DAY, plannedDay(TODAY), TOMORROW];
    answerApi(attendanceApi({ [`get ${OWN}`]: between(ME, ...all) }));
    const router = await startApp('/attendance');
    await press('My days');
    await waitFor(() => expect(router.getPathname()).toBe('/attendance/days'));
    const late = 'Tue, 15 Dec 2026, 08:20 – 17:00 · 8 h 10 min · late 20 min, Present';
    expect(await button(late)).toBeOnTheScreen();
    expect(
      screen.getByRole('button', {
        name: 'Wed, 16 Dec 2026, 08:00 – 16:00 · Day shift (synthetic), Planned',
      }),
    ).toBeOnTheScreen();
    const dates = screen.getAllByText(/ Dec 2026$/).map((text) => String(text.props.children));
    expect(dates).toEqual(['Wed, 16 Dec 2026', 'Tue, 15 Dec 2026']);
    // The first one is for the chart behind it.
    expect(params(OWN).slice(1)).toEqual([{ start_date: '2026-12-01', end_date: '2026-12-31' }]);
    // What is planned isn't listed as recorded, and nothing was recorded next month.
    expect(screen.queryByText('Thu, 17 Dec 2026')).toBeNull();
    expect(screen.getByRole('button', { name: 'Next month' })).toBeDisabled();

    await press('Previous month');
    expect(await button('Mon, 30 Nov 2026, 08:00 – no check-out, No check-out')).toBeOnTheScreen();
    expect(params(OWN).at(-1)).toEqual({ start_date: '2026-11-01', end_date: '2026-11-30' });
  });

  it('show what is planned, from tomorrow on', async () => {
    answerApi(attendanceApi({ [`get ${OWN}`]: between(ME, plannedDay(TODAY), TOMORROW) }));
    await startApp('/attendance/days');
    await fireEvent.press(await screen.findByRole('tab', { name: 'Planned' }));
    expect(await button(/^Thu, 17 Dec 2026/)).toBeOnTheScreen();
    expect(params(OWN).at(-1)).toEqual({ start_date: '2026-12-17', end_date: '2027-01-16' });
    expect(screen.queryByRole('button', { name: 'Previous month' })).toBeNull();
  });

  it('say when one is on leave, for all of it or for half', async () => {
    const away = plannedDay('2026-12-18', { work: null, time_off: 'full' });
    const half = plannedDay('2026-12-17', { time_off: 'afternoon' });
    answerApi(attendanceApi({ [`get ${OWN}`]: between(ME, half, away) }));
    await startApp('/attendance/days');
    await fireEvent.press(await screen.findByRole('tab', { name: 'Planned' }));
    expect(await button('Fri, 18 Dec 2026, On leave, On leave')).toBeOnTheScreen();
    expect(
      await button(
        'Thu, 17 Dec 2026, 08:00 – 16:00 · Day shift (synthetic) · on leave in the afternoon, Planned',
      ),
    ).toBeOnTheScreen();
  });

  it('say how each time was recorded', async () => {
    const stay = syntheticStay(`${YESTERDAY}T06:20:00Z`, `${YESTERDAY}T15:00:00Z`, {
      check_in_received_at: `${YESTERDAY}T08:00:00Z`,
      check_in_place: 'outside',
      check_in_distance_meters: 1250,
      check_out_method: 'manual',
      check_out_place: 'unknown',
    });
    const day = recordedDay(YESTERDAY, { worked_minutes: 490, extra_minutes: 60, stays: [stay] });
    answerApi(attendanceApi({ [`get ${OWN}`]: between(ME, day) }));
    const router = await startApp(`/attendance/days/${YESTERDAY}`);
    expect(
      await screen.findByText(
        '15 Dec 2026, 08:20 · sent 15 Dec 2026, 10:00 · 1,250 m outside the places of work',
      ),
    ).toBeOnTheScreen();
    expect(
      screen.getByText('15 Dec 2026, 17:00 · entered afterwards · location not known'),
    ).toBeOnTheScreen();
    expect(screen.getByText('1 h')).toBeOnTheScreen();
    expect(params(OWN)).toEqual([{ start_date: YESTERDAY, end_date: YESTERDAY }]);
    await press('Correct a day');
    await waitFor(() =>
      expect(router.getPathnameWithParams()).toBe(`/attendance/corrections/new?date=${YESTERDAY}`),
    );
  });

  it('are corrected only once they are over, but overtime is asked for ahead', async () => {
    answerApi(attendanceApi({ [`get ${OWN}`]: between(ME, plannedDay(TODAY)) }));
    await startApp(`/attendance/days/${TODAY}`);
    expect(await button('Ask for overtime')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Correct a day' })).toBeNull();
  });

  it('has nothing for a day before they joined, or a link to no day at all', async () => {
    answerApi(attendanceApi({ [`get ${OWN}`]: between(ME) }));
    await startApp('/attendance/days/2020-01-01');
    expect(await screen.findByText('No attendance for this day')).toBeOnTheScreen();
    await settleApp();
    await startApp('/attendance/days/2026-13-45');
    expect(await screen.findByText('No attendance for this day')).toBeOnTheScreen();
    expect(params(OWN)).toHaveLength(1);
  });
});

describe('on the device', () => {
  const keptKeys = () =>
    queryClient
      .getQueryCache()
      .findAll({ queryKey: ['attendance'] })
      .filter((query) => query.meta?.offline === true)
      .map((query) => query.queryKey.slice(1, 3));

  it('are kept one’s own days and where today stands, and nobody else’s days', async () => {
    const api = {
      [`get ${OWN}`]: between(ME, LATE_DAY),
      'get /attendance-days': between(SARA, LATE_DAY),
    };
    answerApi(attendanceApi(api, worker(MANAGER_GRANTS)));
    await startApp('/attendance');
    await press('My days');
    await waitFor(() => expect(keptKeys()).toEqual([['now'], ['days', 'me'], ['days', 'me']]));
    await settleApp();
    await startApp(`/attendance/employees/e-sara/${YESTERDAY}`);
    expect(await screen.findByText('Sara (synthetic)')).toBeOnTheScreen();
    expect(params('/attendance-days')).toHaveLength(1);
    expect(keptKeys()).not.toContainEqual(['days', 'e-sara']);
  });
});

describe('the team', () => {
  const manager = worker(MANAGER_GRANTS);

  it('is on the board of a day, with who is in and who was late', async () => {
    const list = page(BOARD);
    const day = BOARD[1]?.day ?? plannedDay(TODAY);
    answerApi(
      attendanceApi(
        { 'get /attendance-board': list, 'get /attendance-days': between(SARA, day) },
        manager,
      ),
    );
    const router = await startApp('/attendance');
    await press('Team board');
    expect(
      await button('Sara (synthetic), 08:15 – no check-out · late 15 min, Under way'),
    ).toBeOnTheScreen();
    expect(params('/attendance-board')[0]).toMatchObject({ date: TODAY });
    expect(screen.queryByRole('button', { name: 'Today' })).toBeNull();

    await press('Next day');
    await waitFor(() =>
      expect(params('/attendance-board').at(-1)).toMatchObject({ date: '2026-12-17' }),
    );
    await press('Today');
    expect(screen.getByText('Wed, 16 Dec 2026')).toBeOnTheScreen();

    await press(/^Sara/);
    await waitFor(() => expect(router.getPathname()).toBe(`/attendance/employees/e-sara/${TODAY}`));
    expect(await screen.findByText('Sara (synthetic)')).toBeOnTheScreen();
    expect(params('/attendance-days')[0]).toMatchObject({ employee_id: 'e-sara' });
    // Their day isn't over, and nobody asks for another's overtime.
    expect(screen.queryByRole('button', { name: 'Enter attendance' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Ask for overtime' })).toBeNull();
  });

  it('is narrowed to a department', async () => {
    const department = { id: 'd-1', code: 'ENG', name_en: 'Engineering', name_ar: null };
    answerApi(
      attendanceApi(
        { 'get /attendance-board': page(BOARD), 'get /departments': page([department]) },
        manager,
      ),
    );
    await startApp('/attendance/board');
    await press('Department: All departments');
    await press(/^Engineering/);
    await waitFor(() =>
      expect(params('/attendance-board').at(-1)).toMatchObject({ department_id: 'd-1' }),
    );
  });

  it('counts the days the way Arabic does', async () => {
    usePreferencesStore.setState({ language: 'ar' });
    const some = { ...REPORT[0]!, attended_days: 8, planned_days: 23 };
    const few = {
      ...some,
      employee: { ...some.employee, id: 'e-9' },
      attended_days: 1,
      planned_days: 4,
    };
    answerApi(attendanceApi({ 'get /attendance-report': page([some, few]) }, manager));
    await startApp('/attendance/report');
    const plain = (text: string) => text.replace(/[\u200e\u2066-\u2069]/g, '');
    const lines = await screen.findAllByText(/حضر/);
    expect(lines.map((line) => plain(String(line.props.children)).split(' · ')[0])).toEqual([
      'حضر 8، والمخطط 23 يومًا',
      'حضر 1، والمخطط 4 أيام',
    ]);
  });

  it('has a report of each month, with only what there is any of', async () => {
    answerApi(
      attendanceApi(
        { 'get /attendance-report': page(REPORT), 'get /attendance-days': between(SARA) },
        manager,
      ),
    );
    const router = await startApp('/attendance/report');
    expect(await screen.findByText('10 of 12 days · 75 h 30 min')).toBeOnTheScreen();
    expect(
      screen.getByText('on leave: 1.5 · absent: 1 · not recorded: 1 · late 35 min · overtime 1 h'),
    ).toBeOnTheScreen();
    await press('Previous month');
    await waitFor(() =>
      expect(params('/attendance-report').at(-1)).toMatchObject({
        start_date: '2026-11-01',
        end_date: '2026-11-30',
      }),
    );
    // It opens their days of that month.
    await press(/^Sara/);
    await waitFor(() => expect(router.getPathname()).toBe('/attendance/employees/e-sara'));
    await waitFor(() =>
      expect(params('/attendance-days')[0]).toEqual({
        employee_id: 'e-sara',
        start_date: '2026-11-01',
        end_date: '2026-11-30',
      }),
    );
  });

  it('isn’t shown to whoever may only see their own', async () => {
    answerApi(attendanceApi({}));
    await startApp('/attendance');
    expect(await button('My days')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Team board' })).toBeNull();
    for (const url of ['board', 'report', 'employees/e-sara', `employees/e-sara/${TODAY}`]) {
      await settleApp();
      await startApp(`/attendance/${url}`);
      expect(await screen.findByText('No access')).toBeOnTheScreen();
    }
    expect(requestsTo('get', '/attendance-board')).toHaveLength(0);
    expect(requestsTo('get', '/attendance-days')).toHaveLength(0);
  });

  it('is there for whoever has no attendance of their own', async () => {
    const nobody = { status: 404, data: envelope('not_found') };
    answerApi(attendanceApi({ 'get /me/attendance': nobody }, manager));
    await startApp('/attendance');
    expect(await button('Team board')).toBeOnTheScreen();
    await waitFor(() => expect(screen.queryByRole('button', { name: 'My days' })).toBeNull());
    expect(screen.queryByRole('button', { name: 'Check in' })).toBeNull();
    expect(screen.getByRole('button', { name: 'Corrections' })).toBeOnTheScreen();
    // They are others' corrections, so nothing here is called theirs.
    expect(screen.queryByText('Mine')).toBeNull();
    expect(screen.getAllByText('The team')).toHaveLength(1);
  });

  it('doesn’t lose one’s own days to an answer that failed', async () => {
    const failed = { status: 500, data: envelope('internal_error') };
    answerApi(attendanceApi({ 'get /me/attendance': failed }, manager));
    await startApp('/attendance');
    await waitFor(() => expect(requestsTo('get', '/me/attendance').length).toBeGreaterThan(0));
    await act(async () => jest.advanceTimersByTimeAsync(20_000));
    expect(await button('My days')).toBeOnTheScreen();
  });
});
