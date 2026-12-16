import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { pickDate } from '@tests/utils/datePicker';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import {
  CORRECTION,
  days,
  LATE_DAY,
  MANAGER_GRANTS,
  ME,
  NOW,
  now,
  OVERTIME,
  plannedDay,
  SARA,
  worker,
  YESTERDAY,
} from './attendanceFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const CORRECTIONS = '/attendance-corrections';
const OVERTIMES = '/overtime-requests';
const INSTANCE = '/workflow-instances/inst-1';
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const created = (data: unknown): MockAnswer => ({ status: 201, data });
const sent = (url: string) => JSON.parse(String(requestsTo('post', url)[0]?.data)) as unknown;
const button = (name: string | RegExp) => screen.findByRole('button', { name });
const press = async (name: string | RegExp) => fireEvent.press(await button(name));
const clock = (hours: number, minutes = 0) => new Date(2026, 11, 13, hours, minutes);
const type = (label: string, text: string) =>
  fireEvent.changeText(screen.getByLabelText(label), text);

/** An approval whose requester is the signed-in test user, unless another id is given. */
const approval = (status: string, requester = '00000000-0000-4000-8000-0000000000aa') => ({
  id: 'inst-1',
  workflow_definition_id: 'wf-1',
  workflow_name_en: 'Attendance',
  workflow_name_ar: null,
  workflow_version_id: 'wfv-1',
  entity_type: 'attendance.correction',
  entity_id: 'c-1',
  reference: 'COR-2026-0001',
  status,
  requester: { id: requester, email: 'test.user@ems-demo.example', display_name: 'Test User' },
  prepared_by_user_id: null,
  current_step_order: 1,
  cancellable_in_review: true,
  amount: null,
  submitted_at: '2026-12-16T08:00:00Z',
  completed_at: null,
  tasks: [],
  actions: [],
  generic_request: null,
});

function requestsApi(
  routes: Record<string, MockAnswer | MockHandler>,
  bootstrap: MockAnswer = worker(),
) {
  return apiRoutes(
    {
      'get /me/attendance': ok(now()),
      'get /me/attendance-days': days(ME, LATE_DAY),
      'get /request-catalog': ok({ items: [] }),
      [`get ${CORRECTIONS}/c-1`]: ok(CORRECTION),
      [`get ${OVERTIMES}/o-1`]: ok(OVERTIME),
      [`get ${INSTANCE}`]: ok(approval('in_review')),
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

describe('a correction', () => {
  it('starts from what the day has, and is sent for approval', async () => {
    answerApi(requestsApi({ [`post ${CORRECTIONS}`]: created(CORRECTION) }));
    const router = await startApp(`/attendance/corrections/new?date=${YESTERDAY}`);
    expect(await button('Check-in, required: 08:20')).toBeOnTheScreen();
    expect(screen.getByText('Tue, 15 Dec 2026')).toBeOnTheScreen();
    // Whoever may not see the organization's places isn't asked for one.
    expect(screen.queryByRole('button', { name: /^Place of work/ })).toBeNull();

    await press('Send for approval');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    expect(requestsTo('post', CORRECTIONS)).toHaveLength(0);

    await pickDate('Check-in, required: 08:20', clock(8));
    // Until one in the morning: the form says that this is the next day.
    await pickDate('Check-out, required: 17:00', clock(1));
    expect(screen.getByText('16 Dec 2026')).toBeOnTheScreen();
    await type('Reason, required', 'The phone was empty');
    await press('Send for approval');
    await waitFor(() => expect(router.getPathname()).toBe('/attendance/corrections/c-1'));
    expect(sent(CORRECTIONS)).toEqual({
      work_date: YESTERDAY,
      request_type_id: null,
      reason: 'The phone was empty',
      stays: [
        {
          check_in_at: '2026-12-15T06:00:00.000Z',
          check_out_at: '2026-12-15T23:00:00.000Z',
          work_mode: 'office',
          business_location_id: null,
        },
      ],
    });
    expect(requestsTo('post', CORRECTIONS)[0]?.headers?.['Idempotency-Key']).toBeTruthy();
    expect(screen.getAllByText('Sent for approval').length).toBeGreaterThan(0);
  });

  it('never takes its times from the plan', async () => {
    answerApi(requestsApi({ 'get /me/attendance-days': days(ME, plannedDay(YESTERDAY)) }));
    await startApp(`/attendance/corrections/new?date=${YESTERDAY}`);
    expect(await button('Check-in, required: Not chosen')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Check-out, required: Not chosen' })).toBeTruthy();
    await type('Reason, required', 'Synthetic');
    await press('Send for approval');
    expect(await screen.findAllByText('Fill in this field.')).toHaveLength(2);
  });

  it('can have several check-ins, or none at all', async () => {
    answerApi(requestsApi({ [`post ${CORRECTIONS}`]: created(CORRECTION) }));
    await startApp(`/attendance/corrections/new?date=${YESTERDAY}`);
    await press('Add a check-in');
    expect(await screen.findByText('Check-in 2')).toBeOnTheScreen();
    for (let left = 2; left > 0; left -= 1) {
      await fireEvent.press(screen.getAllByRole('button', { name: 'Remove' })[0]!);
    }
    expect(await screen.findByText('Not at work that day')).toBeOnTheScreen();
    await type('Reason, required', 'On another site');
    await press('Send for approval');
    await waitFor(() => expect(requestsTo('post', CORRECTIONS)).toHaveLength(1));
    expect(sent(CORRECTIONS)).toMatchObject({ stays: [] });
  });

  it('explains a time that the API can’t place, at that time', async () => {
    const refused = {
      status: 422,
      data: envelope('validation_error', 'Check the fields.', [
        { field: 'stays.0.check_out_at', code: 'out_of_range', message: 'Out.', params: {} },
      ]),
    };
    answerApi(requestsApi({ [`post ${CORRECTIONS}`]: refused }));
    await startApp(`/attendance/corrections/new?date=${YESTERDAY}`);
    await button('Check-in, required: 08:20');
    await type('Reason, required', 'Synthetic');
    await press('Send for approval');
    // At the field, and not with the form's other problems.
    expect(await screen.findByText(/^This time doesn't belong to the day/)).toBeOnTheScreen();
  });

  it('asks which kind of request it is only when there are several', async () => {
    const types = ['Correction', 'Correction at a client'].map((name, index) => ({
      id: `t-${index}`,
      code: `T${index}`,
      name_en: name,
      name_ar: null,
      icon: null,
      description_en: null,
      description_ar: null,
      entity_type: 'attendance.correction',
    }));
    answerApi(
      requestsApi({
        'get /request-catalog': ok({ items: types }),
        [`post ${CORRECTIONS}`]: created(CORRECTION),
      }),
    );
    await startApp(`/attendance/corrections/new?date=${YESTERDAY}`);
    await press(/^Kind of request/);
    await press('Correction at a client');
    await type('Reason, required', 'Synthetic');
    await press('Send for approval');
    await waitFor(() => expect(requestsTo('post', CORRECTIONS)).toHaveLength(1));
    expect(sent(CORRECTIONS)).toMatchObject({ request_type_id: 't-1' });
  });

  it('that was returned is changed and sent again', async () => {
    const returned = { ...CORRECTION, status: 'returned' as const };
    const resubmit = `${CORRECTIONS}/c-1/actions/resubmit`;
    answerApi(
      requestsApi({
        [`get ${CORRECTIONS}/c-1`]: ok(returned),
        [`get ${INSTANCE}`]: ok(approval('returned')),
        [`post ${resubmit}`]: ok(CORRECTION),
      }),
    );
    const router = await startApp('/attendance/corrections/c-1');
    expect(await screen.findByText('08:00 – 17:00')).toBeOnTheScreen();
    await press('Change and send again');
    // What was asked, and not what the day has.
    expect(await button('Check-in, required: 08:00')).toBeOnTheScreen();
    await type('Reason, required', 'With the gate’s record');
    await press('Send for approval');
    await waitFor(() => expect(router.getPathname()).toBe('/attendance/corrections/c-1'));
    expect(sent(resubmit)).toEqual({
      version: 2,
      reason: 'With the gate’s record',
      stays: [
        {
          check_in_at: '2026-12-15T06:00:00.000Z',
          check_out_at: '2026-12-15T15:00:00.000Z',
          work_mode: 'office',
          business_location_id: null,
        },
      ],
    });
  });

  it('in review stays where its workflow lets nobody withdraw it', async () => {
    const fixed = { ...approval('in_review'), cancellable_in_review: false };
    answerApi(requestsApi({ [`get ${INSTANCE}`]: ok(fixed) }));
    await startApp('/attendance/corrections/c-1');
    await waitFor(() => expect(requestsTo('get', INSTANCE).length).toBeGreaterThan(0));
    await act(async () => jest.advanceTimersByTimeAsync(100));
    expect(screen.getByText('The phone was empty')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Withdraw' })).toBeNull();
  });

  it('in review is withdrawn by whoever asked, and by nobody else', async () => {
    const cancel = `${CORRECTIONS}/c-1/actions/cancel`;
    const cancelled = ok({ ...CORRECTION, status: 'cancelled' });
    answerApi(requestsApi({ [`post ${cancel}`]: cancelled }));
    await startApp('/attendance/corrections/c-1');
    await press('Withdraw');
    expect(screen.queryByRole('button', { name: 'Change and send again' })).toBeNull();
    await fireEvent.press(screen.getAllByRole('button', { name: 'Withdraw' }).at(-1)!);
    await waitFor(() => expect(requestsTo('post', cancel)).toHaveLength(1));
    expect(sent(cancel)).toEqual({ version: 2, comment: null });

    await settleApp();
    answerApi(requestsApi({ [`get ${INSTANCE}`]: ok(approval('in_review', 'u-other')) }));
    await startApp('/attendance/corrections/c-1');
    expect(await screen.findByText('The phone was empty')).toBeOnTheScreen();
    await waitFor(() => expect(requestsTo('get', INSTANCE).length).toBeGreaterThan(0));
    expect(screen.queryByRole('button', { name: 'Withdraw' })).toBeNull();
  });
});

describe('the lists', () => {
  it('show one’s own, and lead to a new one by way of its day', async () => {
    answerApi(requestsApi({ 'get /me/attendance-corrections': page([CORRECTION]) }));
    const router = await startApp('/attendance/corrections');
    expect(
      await button('Tue, 15 Dec 2026, 08:00 – 17:00, The phone was empty, In review'),
    ).toBeOnTheScreen();
    expect(screen.queryByRole('tab', { name: "Everyone's" })).toBeNull();
    await press('Correct a day');
    await waitFor(() => expect(router.getPathname()).toBe('/attendance/days'));
  });

  it('show everybody’s to whoever sees their attendance, with what HR entered', async () => {
    const entry = {
      ...CORRECTION,
      id: 'c-2',
      employee: SARA,
      number: null,
      origin: 'entry' as const,
      status: 'approved' as const,
      approval: null,
    };
    answerApi(
      requestsApi(
        {
          'get /me/attendance-corrections': page([]),
          [`get ${CORRECTIONS}`]: page([entry]),
          [`get ${CORRECTIONS}/c-2`]: ok(entry),
        },
        worker(MANAGER_GRANTS),
      ),
    );
    await startApp('/attendance/corrections');
    await fireEvent.press(await screen.findByRole('tab', { name: "Everyone's" }));
    const row = /^Sara \(synthetic\), Tue, 15 Dec 2026 · 08:00 – 17:00 · entered by HR/;
    expect(await button(row)).toBeOnTheScreen();
    // Nobody asks for a correction of somebody else's day.
    expect(screen.queryByRole('button', { name: 'Correct a day' })).toBeNull();
    await press(row);
    // Nobody was asked, so there is no approval to show.
    expect(await screen.findByText('Entered')).toBeOnTheScreen();
    expect(requestsTo('get', INSTANCE)).toHaveLength(0);
    expect(screen.queryByRole('button', { name: 'Correct a day' })).toBeNull();
  });
});

describe('overtime', () => {
  it('is asked for in hours and minutes, and says what was worked beyond the plan', async () => {
    answerApi(requestsApi({ [`post ${OVERTIMES}`]: created(OVERTIME) }));
    const router = await startApp(`/attendance/overtime/new?date=${YESTERDAY}`);
    expect(await screen.findByText('That day you worked 1 h beyond your plan.')).toBeOnTheScreen();
    await type('Reason, required', 'Commissioning');
    await press('Send for approval');
    expect(await screen.findByText('Enter how long.')).toBeOnTheScreen();
    await type('Hours', '24');
    await type('Minutes', '1');
    await press('Send for approval');
    expect(await screen.findByText('A day has 24 hours at most.')).toBeOnTheScreen();
    await type('Hours', '1');
    await type('Minutes', '30');
    await press('Send for approval');
    await waitFor(() => expect(router.getPathname()).toBe('/attendance/overtime/o-1'));
    expect(sent(OVERTIMES)).toEqual({
      work_date: YESTERDAY,
      minutes: 90,
      reason: 'Commissioning',
      request_type_id: null,
    });
    expect(await screen.findByText('Commissioning')).toBeOnTheScreen();
  });

  it('shows the API’s answer about how long at the hours', async () => {
    const refused = {
      status: 422,
      data: envelope('validation_error', 'Check the fields.', [
        { field: 'minutes', code: 'out_of_range', message: 'Too much for that day.', params: {} },
      ]),
    };
    answerApi(requestsApi({ [`post ${OVERTIMES}`]: refused }));
    await startApp(`/attendance/overtime/new?date=${YESTERDAY}`);
    await screen.findByText(/beyond your plan\.$/);
    await type('Hours', '2');
    await type('Reason, required', 'Synthetic');
    await press('Send for approval');
    expect(await screen.findByText('Too much for that day.')).toBeOnTheScreen();
  });

  it('that was returned keeps its day', async () => {
    const resubmit = `${OVERTIMES}/o-1/actions/resubmit`;
    const returned = { ...OVERTIME, status: 'returned' as const, minutes: 75 };
    answerApi(
      requestsApi({
        [`get ${OVERTIMES}/o-1`]: ok(returned),
        [`get ${INSTANCE}`]: ok(approval('returned')),
        [`post ${resubmit}`]: ok(OVERTIME),
      }),
    );
    await startApp('/attendance/overtime/o-1');
    await press('Change and send again');
    expect(await screen.findByDisplayValue('15')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: /^Day, required/ })).toBeDisabled();
    await type('Minutes', '0');
    await press('Send for approval');
    await waitFor(() => expect(requestsTo('post', resubmit)).toHaveLength(1));
    expect(sent(resubmit)).toEqual({ minutes: 60, reason: 'Commissioning', version: 1 });
  });
});

describe('attendance entered by HR', () => {
  const ENTRIES = '/attendance-entries';
  const url = `/attendance/employees/e-sara/${YESTERDAY}`;
  const entryApi = (bootstrap: MockAnswer) =>
    requestsApi(
      {
        'get /attendance-days': days(SARA, plannedDay(YESTERDAY)),
        [`post ${ENTRIES}`]: created({ ...CORRECTION, employee: SARA, approval: null }),
      },
      bootstrap,
    );

  it('counts at once, for somebody else’s day', async () => {
    answerApi(entryApi(worker(MANAGER_GRANTS)));
    await startApp(url);
    await press('Enter attendance');
    expect(await screen.findByText('Sara (synthetic)')).toBeOnTheScreen();
    await pickDate('Check-in, required: Not chosen', clock(8));
    await pickDate('Check-out, required: Not chosen', clock(16));
    await type('Reason, required', 'From the gate’s record');
    // Nobody approves it, so it isn't sent for approval.
    await press('Save');
    await waitFor(() => expect(requestsTo('post', ENTRIES)).toHaveLength(1));
    expect(sent(ENTRIES)).toEqual({
      employee_id: 'e-sara',
      work_date: YESTERDAY,
      reason: 'From the gate’s record',
      stays: [
        {
          check_in_at: '2026-12-15T06:00:00.000Z',
          check_out_at: '2026-12-15T14:00:00.000Z',
          work_mode: 'office',
          business_location_id: null,
        },
      ],
    });
  });

  it('needs its own permission', async () => {
    answerApi(entryApi(worker({ 'attendance.view': 'organization' })));
    await startApp(url);
    expect(await screen.findByText('Sara (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Enter attendance' })).toBeNull();
    await settleApp();
    await startApp(`${url}/entry`);
    expect(await screen.findByText('No access')).toBeOnTheScreen();
  });
});
