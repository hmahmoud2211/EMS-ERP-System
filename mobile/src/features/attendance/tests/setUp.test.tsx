import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { pickDate } from '@tests/utils/datePicker';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import type { MockAnswer, MockHandler } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { MANAGER_GRANTS, ME, NOW, now, SARA, TODAY, worker } from './attendanceFixtures';
import {
  COVER,
  created,
  DAY_SHIFT,
  GIVEN,
  NIGHT_SHIFT,
  OFFICE_WEEK,
  ok,
  ROTA,
  SETTINGS,
} from './setUpFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const button = (name: string | RegExp) => screen.findByRole('button', { name });
const press = async (name: string | RegExp) => fireEvent.press(await button(name));
const turn = (name: string, on: boolean) =>
  fireEvent(screen.getByRole('switch', { name }), 'valueChange', on);
const type = (label: string, text: string) =>
  fireEvent.changeText(screen.getByLabelText(label), text);
const clock = (hours: number) => new Date(2026, 11, 13, hours, 0);
const december = (day: number) => new Date(2026, 11, day, 12);
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;
const params = (url: string) =>
  requestsTo('get', url).map((request) => request.params as Record<string, unknown>);
const done = (method: string, url: string) =>
  waitFor(() => expect(requestsTo(method, url)).toHaveLength(1));

const EMPLOYEES = [ME, SARA].map((employee) => ({
  ...employee,
  user_id: null,
  photo_file_id: null,
  work_email: null,
  work_phone: null,
  department: { id: 'd-1', code: 'ENG', name_en: 'Engineering', name_ar: null },
  job_position: null,
}));

function setUpApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  bootstrap: MockAnswer = worker(MANAGER_GRANTS),
) {
  return apiRoutes(
    {
      'get /me/attendance': ok(now()),
      'get /shifts': page([DAY_SHIFT, NIGHT_SHIFT]),
      'get /shifts/s-night': ok(NIGHT_SHIFT),
      'get /work-schedules': page([OFFICE_WEEK, ROTA]),
      'get /work-schedules/w-week': ok(OFFICE_WEEK),
      'get /work-schedules/w-rota': ok(ROTA),
      'get /schedule-assignments': page([GIVEN]),
      'get /shift-assignments': page([COVER]),
      'get /attendance-settings': ok(SETTINGS),
      'get /employee-directory': page(EMPLOYEES),
      'get /business-locations': page([]),
      ...routes,
    },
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

describe('shifts', () => {
  it('are listed with their hours, and made anew', async () => {
    answerApi(setUpApi({ 'post /shifts': created(DAY_SHIFT) }));
    const router = await startApp('/attendance/shifts');
    expect(await screen.findByText('DAY · 08:00 – 16:00 · break 30 min')).toBeOnTheScreen();
    expect(screen.getByText('NIGHT · 20:00 – 08:00')).toBeOnTheScreen();
    await press('New shift');
    await screen.findByLabelText('Code, required');
    await type('Code, required', 'EVE');
    await type('Name in English', 'Evening');
    await pickDate('Starts at, required: Not chosen', clock(16));
    await pickDate('Ends at, required: Not chosen', clock(23));
    await press('Save');
    await done('post', '/shifts');
    expect(sent('post', '/shifts')).toEqual({
      code: 'EVE',
      name_en: 'Evening',
      name_ar: null,
      start_time: '16:00',
      end_time: '23:00',
      break_minutes: 0,
    });
    await waitFor(() => expect(router.getPathname()).toBe('/attendance/shifts'));
  });

  it('are changed, switched off, and deleted', async () => {
    const off = '/shifts/s-night/actions/deactivate';
    answerApi(
      setUpApi({
        'patch /shifts/s-night': ok(NIGHT_SHIFT),
        [`post ${off}`]: ok({ ...NIGHT_SHIFT, status: 'inactive' }),
        'delete /shifts/s-night': { status: 204 },
      }),
    );
    await startApp('/attendance/shifts/s-night');
    // No break is shown as none, and not as a nought.
    expect((await screen.findByLabelText('Break in minutes')).props.value).toBe('');
    await type('Break in minutes', '45');
    await press('Save');
    await done('patch', '/shifts/s-night');
    expect(sent('patch', '/shifts/s-night')).toMatchObject({ version: 1, break_minutes: 45 });
    await settleApp();

    await startApp('/attendance/shifts/s-night');
    confirmWith('Deactivate');
    await press('Deactivate');
    await done('post', off);
    confirmWith('Delete');
    await press('Delete');
    await done('delete', '/shifts/s-night');
  });

  it('are only read without their permission', async () => {
    answerApi(setUpApi({}, worker({ 'attendance.view': 'organization' })));
    await startApp('/attendance/shifts');
    expect(await screen.findByText('Day shift')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'New shift' })).toBeNull();
    for (const url of [
      'shifts/new',
      'schedules/new',
      'assignments/new',
      'assignments/shifts/new',
    ]) {
      await settleApp();
      await startApp(`/attendance/${url}`);
      expect(await screen.findByText('No access')).toBeOnTheScreen();
    }
  });
});

describe('work schedules', () => {
  it('say how they repeat, and what is worked on which days', async () => {
    answerApi(setUpApi());
    await startApp('/attendance/schedules');
    expect(await screen.findByText('OFFICE · Weekly')).toBeOnTheScreen();
    await press(/ROTA · Starts again after 6 days/);
    await screen.findByText('Days 1–2');
    const row = (label: string) => screen.getByText(label).parent;
    expect(row('Days 1–2')).toHaveTextContent(/08:00 – 16:00 · Day shift · Office$/);
    expect(row('Days 3–4')).toHaveTextContent(/20:00 – 08:00 · Night shift · Office$/);
    expect(row('Days 5–6')).toHaveTextContent(/Day off$/);
    expect(screen.getByText('Holidays are worked')).toBeOnTheScreen();
    expect(screen.getByText('1 Dec 2026')).toBeOnTheScreen();
  });

  it('are a week, whose next day takes the shift of the one before', async () => {
    answerApi(setUpApi({ 'post /work-schedules': created(OFFICE_WEEK) }));
    const router = await startApp('/attendance/schedules/new');
    await screen.findByLabelText('Code, required');
    await type('Code, required', 'OFFICE');
    await type('Name in English', 'Office week');
    await press('Save');
    expect(await screen.findByText('Switch on at least one day.')).toBeOnTheScreen();

    await turn('Sunday', true);
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await press('Shift, required: Not chosen');
    await press(/^Day shift/);
    await turn('Monday', true);
    expect(
      await screen.findAllByRole('button', { name: 'Shift, required: Day shift' }),
    ).toHaveLength(2);
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/attendance/schedules/w-week'));
    expect(sent('post', '/work-schedules')).toEqual({
      code: 'OFFICE',
      name_en: 'Office week',
      name_ar: null,
      cycle_days: 7,
      cycle_starts_on: null,
      timezone: null,
      follows_holidays: true,
      days: [
        { day: 7, shift_id: 's-day', work_mode: 'office' },
        { day: 1, shift_id: 's-day', work_mode: 'office' },
      ],
    });
  });

  it('keep a day’s own shift when it is switched off and on again', async () => {
    answerApi(setUpApi());
    await startApp('/attendance/schedules/new');
    await screen.findByLabelText('Code, required');
    await turn('Sunday', true);
    await press('Shift, required: Not chosen');
    await press(/^Day shift/);
    await turn('Monday', true);
    const [, monday] = await screen.findAllByRole('button', { name: 'Shift, required: Day shift' });
    await fireEvent.press(monday!);
    await press(/^Night shift/);
    expect(await button('Shift, required: Night shift')).toBeOnTheScreen();
    await turn('Monday', false);
    await waitFor(() =>
      expect(screen.queryByRole('button', { name: 'Shift, required: Night shift' })).toBeNull(),
    );
    await turn('Monday', true);
    expect(await button('Shift, required: Night shift')).toBeOnTheScreen();
  });

  it('need the first day of a rota', async () => {
    answerApi(setUpApi());
    await startApp('/attendance/schedules/new');
    await screen.findByLabelText('Code, required');
    await type('Code, required', 'ROTA');
    await type('Name in English', 'Rota');
    await fireEvent.press(screen.getByRole('radio', { name: /^Another cycle/ }));
    await press('Shift, required: Not chosen');
    await press(/^Day shift/);
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await pickDate('First day of the cycle, required: Not chosen', december(20));
    await waitFor(() => expect(screen.queryByText('Fill in this field.')).toBeNull());
    expect(requestsTo('post', '/work-schedules')).toHaveLength(0);
  });

  it('are a rota too, whose runs of days are changed', async () => {
    answerApi(setUpApi({ 'patch /work-schedules/w-rota': ok(ROTA) }));
    await startApp('/attendance/schedules/w-rota');
    await press('Edit');
    expect(await screen.findByText('Days 5–6')).toBeOnTheScreen();
    const [first] = screen.getAllByLabelText('How many days, required');
    await fireEvent.changeText(first!, '4');
    expect(await screen.findByText('Days 1–4')).toBeOnTheScreen();
    expect(screen.getByText('Days 7–8')).toBeOnTheScreen();
    expect(screen.getByText('Starts again after 8 days')).toBeOnTheScreen();

    await press('Add days');
    expect(await screen.findByText('Days 9–9')).toBeOnTheScreen();
    await fireEvent.press(screen.getAllByRole('button', { name: 'Remove these days' }).at(-1)!);
    await waitFor(() => expect(screen.queryByText('Days 9–9')).toBeNull());
    await press('Save');
    await done('patch', '/work-schedules/w-rota');
    expect(sent('patch', '/work-schedules/w-rota')).toMatchObject({
      version: 3,
      cycle_days: 8,
      cycle_starts_on: '2026-12-01',
      days: [1, 2, 3, 4, 5, 6].map((day) => ({
        day,
        shift_id: day < 5 ? 's-day' : 's-night',
        work_mode: 'office',
      })),
    });
  });

  it('keep a rota within what the API takes', async () => {
    answerApi(setUpApi());
    await startApp('/attendance/schedules/w-rota/edit');
    const [first] = await screen.findAllByLabelText('How many days, required');
    await fireEvent.changeText(first!, '110');
    await press('Save');
    expect(await screen.findByText('A cycle has 112 days at most.')).toBeOnTheScreen();
    expect(requestsTo('patch', '/work-schedules/w-rota')).toHaveLength(0);
  });
});

describe('who works what', () => {
  it('lists those that go on, or everything there was, and one employee’s', async () => {
    answerApi(setUpApi());
    await startApp('/attendance/assignments');
    expect(
      await screen.findByText('Two on, two off · 2 days ahead in the cycle'),
    ).toBeOnTheScreen();
    expect(screen.getByText('From 1 Dec 2026')).toBeOnTheScreen();
    expect(params('/schedule-assignments')[0]).toMatchObject({ last_day__gte: TODAY });

    await press('Employee: All employees');
    await press('Sara (synthetic), Engineering');
    await waitFor(() =>
      expect(params('/schedule-assignments').at(-1)).toMatchObject({ employee_id: 'e-sara' }),
    );
    await fireEvent.press(await screen.findByRole('radio', { name: 'Period: All' }));
    await waitFor(() =>
      expect(params('/schedule-assignments').at(-1)).not.toHaveProperty('last_day__gte'),
    );
  });

  it('gives a schedule to several at once', async () => {
    answerApi(setUpApi({ 'post /schedule-assignments': created({ items: [GIVEN] }) }));
    await startApp('/attendance/assignments');
    await press('Give a schedule');
    await press(/^Employees, required/);
    await press(/^Test User/);
    await press(/^Sara/);
    await press('Done');
    await press('Work schedule, required: Not chosen');
    await press(/^Office week/);
    await waitFor(() => expect(requestsTo('get', '/work-schedules/w-week')).not.toHaveLength(0));
    await act(async () => jest.advanceTimersByTimeAsync(100));
    // A week has no crews.
    expect(screen.queryByLabelText('Days ahead in the cycle')).toBeNull();
    await press('Work schedule, required: Office week');
    await press(/^Two on, two off/);
    await screen.findByLabelText('Days ahead in the cycle');
    await type('Days ahead in the cycle', '3');

    // A crew of one schedule is none of the next.
    await press('Work schedule, required: Two on, two off');
    await press(/^Office week/);
    await press('Work schedule, required: Office week');
    await press(/^Two on, two off/);
    expect((await screen.findByLabelText('Days ahead in the cycle')).props.value).toBe('');
    await type('Days ahead in the cycle', '2');
    await pickDate('From, required: Not chosen', december(20));
    await press('Save');
    await done('post', '/schedule-assignments');
    expect(sent('post', '/schedule-assignments')).toEqual({
      employee_ids: ['e-me', 'e-sara'],
      work_schedule_id: 'w-rota',
      starts_on: '2026-12-20',
      ends_on: null,
      cycle_offset: 2,
      business_location_id: null,
    });
  });

  it('needs somebody to give a schedule to', async () => {
    answerApi(setUpApi());
    await startApp('/attendance/assignments/new');
    await press('Work schedule, required: Not chosen');
    await press(/^Office week/);
    await pickDate('From, required: Not chosen', december(20));
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    expect(requestsTo('post', '/schedule-assignments')).toHaveLength(0);
  });

  it('is only read without the permission', async () => {
    answerApi(setUpApi({}, worker({ 'attendance.view': 'organization' })));
    await startApp('/attendance/assignments');
    expect(await screen.findByText('From 1 Dec 2026')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Sara/ })).toBeNull();
    await fireEvent.press(screen.getByRole('tab', { name: 'Other shifts' }));
    expect(await screen.findByText('Night shift · Office')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Sara/ })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Give another shift' })).toBeNull();
  });

  it('changes when one ends, and not whose or which it is', async () => {
    answerApi(setUpApi({ 'patch /schedule-assignments/a-1': ok(GIVEN) }));
    await startApp('/attendance/assignments');
    await press(/^Sara/);
    expect(await button('Work schedule, required: Two on, two off')).toBeDisabled();
    await pickDate('To: Not chosen', december(1));
    await press('Save');
    await done('patch', '/schedule-assignments/a-1');
    expect(sent('patch', '/schedule-assignments/a-1')).toEqual({
      version: 4,
      starts_on: '2026-12-01',
      ends_on: '2026-12-01',
      cycle_offset: 2,
      business_location_id: null,
    });
  });

  it('gives somebody days off, or another shift, and takes it away again', async () => {
    answerApi(
      setUpApi({
        'post /shift-assignments': created({ items: [COVER] }),
        'delete /shift-assignments/sa-1': { status: 204 },
      }),
    );
    await startApp('/attendance/assignments');
    await fireEvent.press(await screen.findByRole('tab', { name: 'Other shifts' }));
    expect(await screen.findByText('Night shift · Office')).toBeOnTheScreen();
    expect(screen.getByText('20 Dec 2026 – 21 Dec 2026')).toBeOnTheScreen();
    await press('Give another shift');
    await press(/^Employees, required/);
    await press(/^Sara/);
    await press('Done');
    await press('Save');
    // The shift, and the first day.
    expect(await screen.findAllByText('Fill in this field.')).toHaveLength(2);
    await fireEvent.press(screen.getByRole('radio', { name: /^Have days off/ }));
    expect(screen.queryByRole('button', { name: /^Shift, required/ })).toBeNull();
    await pickDate('From, required: Not chosen', december(24));
    await press('Save');
    await done('post', '/shift-assignments');
    expect(sent('post', '/shift-assignments')).toEqual({
      employee_ids: ['e-sara'],
      shift_id: null,
      work_mode: null,
      starts_on: '2026-12-24',
      ends_on: '2026-12-24',
      business_location_id: null,
    });

    confirmWith('Delete');
    await press(/^Sara/);
    await done('delete', '/shift-assignments/sa-1');
  });

  it('gives another shift for 31 days at most', async () => {
    answerApi(setUpApi());
    await startApp('/attendance/assignments/shifts/new');
    await button(/^Employees, required/);
    await pickDate('From, required: Not chosen', new Date(2026, 11, 1, 12));
    await pickDate('To: Not chosen', new Date(2027, 0, 1, 12));
    await press('Save');
    expect(await screen.findByText('At most 31 days at once.')).toBeOnTheScreen();
  });
});

describe('the attendance settings', () => {
  it('record absences from a day that has to be chosen', async () => {
    answerApi(setUpApi({ 'put /attendance-settings': ok(SETTINGS) }));
    await startApp('/attendance/settings');
    expect(await screen.findByDisplayValue('72')).toBeOnTheScreen();
    // The organization doesn't ask for the location, so it has nothing to say about it.
    expect(screen.queryByRole('switch', { name: 'Only at places of work' })).toBeNull();
    await turn('Record absences', true);
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await pickDate('From which day, required: Not chosen', december(20));
    await type('Minutes late that are still on time, required', '15');
    await press('Save');
    await done('put', '/attendance-settings');
    expect(sent('put', '/attendance-settings')).toEqual({
      ...SETTINGS,
      late_grace_minutes: 15,
      absences_from: '2026-12-20',
    });
  });

  it('are only read without their permission, and say where the location is asked for', async () => {
    const flags = { 'attendance.location_check': true };
    answerApi(setUpApi({}, worker({ 'attendance.view': 'organization' }, flags)));
    await startApp('/attendance/settings');
    expect(await screen.findByRole('switch', { name: 'Only at places of work' })).toBeDisabled();
    expect(screen.queryByRole('button', { name: 'Save' })).toBeNull();
  });
});
