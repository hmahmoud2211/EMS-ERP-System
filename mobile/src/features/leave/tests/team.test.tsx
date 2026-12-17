import { INSTANCE, syntheticApproval } from '@tests/utils/approvals';
import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { pickDate } from '@tests/utils/datePicker';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import type { MockAnswer, MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import {
  account,
  ANNUAL,
  CASUAL,
  entry,
  LEAVE,
  MANAGER_GRANTS,
  ME,
  NOW,
  SARA,
  SICK,
  worker,
} from './leaveFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const ENTRIES = '/leave-entries';
const ADJUSTMENTS = '/leave-adjustments';
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const created = (data: unknown): MockAnswer => ({ status: 201, data });
const sent = (url: string) => JSON.parse(String(requestsTo('post', url)[0]?.data)) as unknown;
const button = (name: string | RegExp) => screen.findByRole('button', { name });
const press = async (name: string | RegExp) => fireEvent.press(await button(name));
const day = (date: number) => new Date(2026, 11, date);
const write = (label: string, text: string) =>
  fireEvent.changeText(screen.getByLabelText(label), text);
const choose = async (field: string | RegExp, option: string | RegExp) => {
  await press(field);
  await press(option);
};

function teamApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  grants: Record<string, string> = MANAGER_GRANTS,
) {
  return apiRoutes(
    {
      'get /me/leave-balances': ok(account()),
      'get /leave-balances': page([account(SARA), account(ME, [])]),
      'get /leave-balances/e-sara': ok(account(SARA)),
      'get /leave-balances/e-me': ok(account(ME)),
      'get /leave-types': page([ANNUAL, CASUAL, SICK]),
      'get /leave-requests/l-2': ok({ ...LEAVE, id: 'l-2', employee: SARA, approval: null }),
      [`get ${INSTANCE}`]: ok(syntheticApproval('approved')),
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

describe("the team's balances", () => {
  it('shows what everybody has left, and opens one of them', async () => {
    answerApi(teamApi({ 'get /leave-ledger-entries': page([entry({ employee: SARA })]) }));
    const router = await startApp('/leave/balances');
    const sara = await button(/^Sara \(synthetic\)/);
    expect(sara).toHaveTextContent(/Annual: 18.5 days/);
    // A type that is only recorded has nothing to say here.
    expect(sara).not.toHaveTextContent(/Sickness/);
    expect(screen.getByRole('button', { name: /^Test User/ })).toHaveTextContent(/No balances/);
    await press(/^Sara/);
    await waitFor(() => expect(router.getPathname()).toBe('/leave/employees/e-sara'));
    await press(/^Annual/);
    await waitFor(() => expect(router.getPathname()).toBe('/leave/employees/e-sara/t-annual'));
    expect(await screen.findByText('+21 days')).toBeOnTheScreen();
    expect(requestsTo('get', '/leave-ledger-entries')[0]?.params).toMatchObject({
      employee_id: 'e-sara',
      leave_type_id: ANNUAL.id,
    });
    expect(requestsTo('get', '/me/leave-ledger-entries')).toHaveLength(0);
  });

  it('is searched on the server', async () => {
    answerApi(teamApi());
    await startApp('/leave/balances');
    await button(/^Sara/);
    await write('Search employees', 'sara');
    await waitFor(() =>
      expect(requestsTo('get', '/leave-balances').at(-1)?.params).toMatchObject({ q: 'sara' }),
    );
  });

  it('is narrowed to a department', async () => {
    const department = { id: 'd-1', code: 'ENG', name_en: 'Engineering', name_ar: null };
    answerApi(teamApi({ 'get /departments': page([department]) }));
    await startApp('/leave/balances');
    await choose('Department: All departments', /^Engineering/);
    await waitFor(() =>
      expect(requestsTo('get', '/leave-balances').at(-1)?.params).toMatchObject({
        department_id: 'd-1',
      }),
    );
  });

  it('needs the permission, and lets nobody change their own', async () => {
    answerApi(teamApi({}, {}));
    await startApp('/leave/balances');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', '/leave-balances')).toHaveLength(0);
  });

  it.each([
    ['e-me', MANAGER_GRANTS, []],
    ['e-sara', MANAGER_GRANTS, ['Enter leave', 'Adjust a balance']],
    ['e-sara', { 'leave.view': 'department' }, []],
  ])('offers what may be done for %s', async (id, grants, offered) => {
    answerApi(teamApi({}, grants as Record<string, string>));
    await startApp(`/leave/employees/${id}`);
    expect(await screen.findByText('18.5 days left')).toBeOnTheScreen();
    const names = ['Enter leave', 'Adjust a balance'];
    await waitFor(() =>
      expect(names.filter((name) => screen.queryByRole('button', { name }))).toEqual(offered),
    );
  });
});

describe('leave that HR enters', () => {
  it('is of the employee it was opened for, and counts at once', async () => {
    answerApi(teamApi({ [`post ${ENTRIES}`]: created({ ...LEAVE, id: 'l-2', employee: SARA }) }));
    const router = await startApp('/leave/employees/e-sara');
    await press('Enter leave');
    expect(await screen.findByText('Sara (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Employee/ })).toBeNull();
    await choose(/^Type of leave/, 'Sickness');
    await pickDate('First day, required: Not chosen', day(14));
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await write('Reason, required', 'Called in the morning');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/leave/requests/l-2'));
    expect(sent(ENTRIES)).toEqual({
      employee_id: 'e-sara',
      leave_type_id: SICK.id,
      starts_on: '2026-12-14',
      ends_on: '2026-12-14',
      starts_midday: false,
      ends_midday: false,
      reason: 'Called in the morning',
      file_ids: [],
    });
    expect(requestsTo('post', ENTRIES)[0]?.headers?.['Idempotency-Key']).toBeTruthy();
    expect(screen.getByText('The leave is entered.')).toBeOnTheScreen();
  });

  it('is only for whoever may enter it, and of the types in use', async () => {
    answerApi(teamApi({}, { 'leave.view': 'department' }));
    await startApp('/leave/entries/new');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', '/leave-types')).toHaveLength(0);
  });

  it('asks whose it is, opened from the hub, and takes half days', async () => {
    const department = { id: 'd-1', code: 'ENG', name_en: 'Engineering', name_ar: null };
    const people = [{ ...SARA, department }];
    answerApi(
      teamApi({
        'get /employee-directory': page(people),
        [`post ${ENTRIES}`]: created({ ...LEAVE, id: 'l-2' }),
      }),
    );
    await startApp('/leave/entries/new');
    await choose(/^Employee, required/, /^Sara/);
    expect(requestsTo('get', '/leave-types').at(-1)?.params).toMatchObject({ status: 'active' });
    await choose(/^Type of leave/, 'Annual');
    await pickDate('First day, required: Not chosen', day(17));
    await fireEvent.press(await screen.findByRole('radio', { name: 'The afternoon' }));
    await write('Reason, required', 'Synthetic');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', ENTRIES)).toHaveLength(1));
    expect(sent(ENTRIES)).toMatchObject({ starts_midday: true, ends_midday: false });
  });
});

describe('adjusting a balance', () => {
  it('takes days away, with a reason that the employee sees', async () => {
    answerApi(teamApi({ [`post ${ADJUSTMENTS}`]: created(entry({ kind: 'adjustment' })) }));
    const router = await startApp('/leave/employees/e-sara');
    await press('Adjust a balance');
    expect(await button('Counts from, required: 16 Dec 2026')).toBeOnTheScreen();
    // Only a type with a balance has one to adjust: the API lists those.
    expect(requestsTo('get', '/leave-types').at(-1)?.params).toMatchObject({ has_balance: true });
    await choose(/^Type of leave/, 'Annual');
    await fireEvent.press(screen.getByRole('radio', { name: 'Take days away' }));
    await write('Days, required', '1.5');
    await write('Reason, required', 'Counted twice');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/leave/employees/e-sara'));
    expect(sent(ADJUSTMENTS)).toEqual({
      employee_id: 'e-sara',
      leave_type_id: ANNUAL.id,
      effective_on: '2026-12-16',
      days: '-1.5',
      reason: 'Counted twice',
    });
    expect(requestsTo('post', ADJUSTMENTS)[0]?.headers?.['Idempotency-Key']).toBeTruthy();
  });
});

it('an adjustment counts from a day of this leave year that has begun', async () => {
  answerApi(teamApi());
  await startApp('/leave/employees/e-sara');
  await press('Adjust a balance');
  await press('Counts from, required: 16 Dec 2026');
  const picker = screen.getByTestId('date-field-picker').props as {
    minimumDate?: number;
    maximumDate?: number;
  };
  expect(new Date(picker.minimumDate ?? 0)).toEqual(new Date(2026, 0, 1, 12));
  expect(new Date(picker.maximumDate ?? 0)).toEqual(new Date(2026, 11, 16, 12));
});

describe('who is away', () => {
  const away = (id: string, starts_on: string, ends_on: string, status = 'approved') => ({
    id,
    employee: SARA,
    starts_on,
    ends_on,
    starts_midday: false,
    ends_midday: false,
    status,
  });

  it('marks the days of a month, and lists those of the chosen one', async () => {
    const entries = [
      away('l-2', '2026-12-15', '2026-12-17'),
      { ...away('l-3', '2026-12-17', '2026-12-17', 'in_review'), employee: ME },
    ];
    answerApi(teamApi({ 'get /leave-calendar': page(entries) }));
    const router = await startApp('/leave/calendar');
    const sara = await button(/^Sara \(synthetic\)/);
    expect(sara).toHaveTextContent(/15 Dec 2026 – 17 Dec 2026/);
    expect(screen.queryByRole('button', { name: /^Test User/ })).toBeNull();
    const { start_date: from, end_date: to } = requestsTo('get', '/leave-calendar')[0]?.params as {
      start_date: string;
      end_date: string;
    };
    expect([from <= '2026-12-01', to >= '2026-12-31']).toEqual([true, true]);
    // Beside what it says, a day on which somebody is away has a dot.
    const dotOf = (name: RegExp) =>
      screen
        .getByRole('button', { name })
        .children.map((child) =>
          typeof child === 'string' ? child : (child.props as { style: unknown }).style,
        )[1];
    expect(dotOf(/^15 December 2026/)).not.toEqual(dotOf(/^14 December 2026/));
    expect(dotOf(/^13 December 2026/)).toEqual(dotOf(/^14 December 2026/));
    await press(/^17 December 2026, Away: 2/);
    expect(await button(/^Test User \(synthetic\).*In review/)).toBeOnTheScreen();
    await press(/^18 December 2026/);
    expect(await screen.findByText('Nobody is away')).toBeOnTheScreen();
    await press(/^16 December 2026/);
    await press(/^Sara/);
    await waitFor(() => expect(router.getPathname()).toBe('/leave/requests/l-2'));
  });

  it('needs the permission', async () => {
    answerApi(teamApi({}, { 'leave.view': 'department' }));
    await startApp('/leave/calendar');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', '/leave-calendar')).toHaveLength(0);
  });

  it('opens nothing for whoever may only know who is away', async () => {
    const entries = [away('l-2', '2026-12-16', '2026-12-16')];
    answerApi(
      teamApi({ 'get /leave-calendar': page(entries) }, { 'leave.calendar.view': 'department' }),
    );
    await startApp('/leave/calendar');
    expect(await screen.findByText('Sara (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Sara/ })).toBeNull();
  });
});
