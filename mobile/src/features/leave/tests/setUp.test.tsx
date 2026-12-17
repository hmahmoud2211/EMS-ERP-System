import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { pickDate } from '@tests/utils/datePicker';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import type { MockAnswer, MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import type { LeavePolicy } from '../api/setUpApi';
import {
  account,
  ANNUAL,
  CASUAL,
  MANAGER_GRANTS,
  NOW,
  POLICY,
  SICK,
  worker,
  YEAR,
} from './leaveFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const TYPES = '/leave-types';
const POLICIES = '/leave-policies';
const SETTINGS = '/leave-settings';
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const created = (data: unknown): MockAnswer => ({ status: 201, data });
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as unknown;
const button = (name: string | RegExp) => screen.findByRole('button', { name });
const press = async (name: string | RegExp) => fireEvent.press(await button(name));
const write = (label: string | RegExp, text: string) =>
  fireEvent.changeText(screen.getByLabelText(label), text);
const choose = async (field: string | RegExp, option: string | RegExp) => {
  await press(field);
  await press(option);
};
const pick = (name: string | RegExp) => fireEvent.press(screen.getByRole('radio', { name }));
const turn = (name: string, on: boolean) =>
  fireEvent(screen.getByRole('switch', { name }), 'valueChange', on);

function setUpApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  grants: Record<string, string> = MANAGER_GRANTS,
) {
  return apiRoutes(
    {
      'get /me/leave-balances': ok(account()),
      [`get ${TYPES}`]: page([ANNUAL, CASUAL, SICK]),
      [`get ${TYPES}/t-annual`]: ok(ANNUAL),
      [`get ${TYPES}/t-casual`]: ok(CASUAL),
      [`get ${POLICIES}`]: page([POLICY]),
      [`get ${POLICIES}/p-1`]: ok(POLICY),
      [`get ${SETTINGS}`]: ok({ year_start_month: 1, is_locked: false, current_year: YEAR }),
      'get /branches': page([
        { id: 'b-1', code: 'ALX', name_en: 'Alexandria', name_ar: null, status: 'active' },
      ]),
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

describe('types of leave', () => {
  it('say how they count, and open for whoever may change them', async () => {
    answerApi(setUpApi());
    const router = await startApp('/leave/types');
    expect(await button(/^Annual/)).toHaveTextContent(
      /ANNUAL · Paid · With a balance · Working days/,
    );
    expect(screen.getByRole('button', { name: /^Sickness/ })).toHaveTextContent(
      /Without a balance · Every day/,
    );
    await press(/^Annual/);
    await waitFor(() => expect(router.getPathname()).toBe('/leave/types/t-annual'));
  });

  it('are only read by everybody else who sees leave', async () => {
    answerApi(setUpApi({}, { 'leave.view': 'department' }));
    await startApp('/leave/types');
    expect(await screen.findByText('Sickness')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Sickness/ })).toBeNull();
    expect(screen.queryByRole('button', { name: 'New type of leave' })).toBeNull();
  });

  it('are added with how their days count', async () => {
    answerApi(setUpApi({ [`post ${TYPES}`]: created(CASUAL) }));
    const router = await startApp('/leave/types');
    await press('New type of leave');
    await write(/^Code/, 'CASUAL');
    await write(/^Name in English/, 'Casual');
    await turn('Half days', true);
    await pick(/^Every day/);
    await choose(/^Also taken off/, /^Annual/);
    // A type is deducted only where it has days of its own.
    expect(requestsTo('get', TYPES).at(-1)?.params).toMatchObject({
      status: 'active',
      has_balance: true,
    });
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/leave/types'));
    expect(sent('post', TYPES)).toEqual({
      code: 'CASUAL',
      name_en: 'Casual',
      name_ar: null,
      is_paid: true,
      has_balance: true,
      also_deducts_from_id: ANNUAL.id,
      day_count: 'calendar_days',
      allows_half_days: true,
    });
  });

  it('keep how they count once they are there', async () => {
    answerApi(setUpApi({ [`patch ${TYPES}/t-casual`]: ok(CASUAL) }));
    await startApp('/leave/types/t-casual');
    expect(await screen.findByText('Also taken off')).toBeOnTheScreen();
    expect(await screen.findByText('Annual')).toBeOnTheScreen();
    expect(screen.queryByRole('switch', { name: 'With a balance' })).toBeNull();
    expect(screen.queryByRole('radio')).toBeNull();
    await turn('Paid', false);
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', `${TYPES}/t-casual`)).toHaveLength(1));
    expect(sent('patch', `${TYPES}/t-casual`)).toEqual({
      version: 2,
      code: 'CASUAL',
      name_en: 'Casual',
      name_ar: null,
      is_paid: false,
      allows_half_days: true,
    });
  });

  it('are deactivated, once confirmed', async () => {
    confirmWith('Deactivate');
    const url = `${TYPES}/t-annual/actions/deactivate`;
    answerApi(setUpApi({ [`post ${url}`]: ok({ ...ANNUAL, status: 'inactive' }) }));
    await startApp('/leave/types/t-annual');
    await press('Deactivate');
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
  });
});

describe('policies', () => {
  it('say for whom, from when, and how many days, of one type or all', async () => {
    const branch = { id: 'b-1', code: 'ALX', name_en: 'Alexandria', name_ar: null };
    const other = { ...POLICY, id: 'p-2', branch, ends_on: '2026-11-30' } as LeavePolicy;
    answerApi(setUpApi({ [`get ${POLICIES}`]: page([POLICY, other]) }));
    await startApp('/leave/policies');
    expect(
      await screen.findByText('Every branch · 15 days a year · 21 days a year after 6 months'),
    ).toBeOnTheScreen();
    expect(screen.getByText('From 1 Jun 2026')).toBeOnTheScreen();
    expect(screen.getByText(/^Alexandria/)).toBeOnTheScreen();
    expect(screen.getByText('1 Jun 2026 – 30 Nov 2026')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('radio', { name: /Casual/ }));
    await waitFor(() =>
      expect(requestsTo('get', POLICIES).at(-1)?.params).toMatchObject({
        leave_type_id: CASUAL.id,
      }),
    );
  });

  it('are only read by everybody else who sees leave', async () => {
    answerApi(setUpApi({}, { 'leave.view': 'department' }));
    await startApp('/leave/policies');
    expect(await screen.findByText('From 1 Jun 2026')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /From 1 Jun 2026/ })).toBeNull();
    expect(screen.queryByRole('button', { name: 'New policy' })).toBeNull();
  });

  it('give days by service, with their limits', async () => {
    answerApi(setUpApi({ [`post ${POLICIES}`]: created(POLICY) }));
    const router = await startApp('/leave/policies');
    await press('New policy');
    // Nothing about days before there is a type that has some.
    expect(await button(/^Type of leave/)).toBeOnTheScreen();
    expect(screen.queryByText('Days it gives')).toBeNull();
    await choose(/^Type of leave/, 'Annual');
    expect(await screen.findByText('Days it gives')).toBeOnTheScreen();
    await choose(/^Branch/, /^Alexandria/);
    await pickDate('First day, required: Not chosen', new Date(2026, 11, 20));
    await press('Save');
    // How they are given, and how many: the app suggests neither.
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    expect(screen.getByText(/^Enter a number of days, up to 366/)).toBeOnTheScreen();
    expect(requestsTo('post', POLICIES)).toHaveLength(0);

    await pick(/^Month by month/);
    await write('Days a year, required', '15');
    await press('Add a step for longer service');
    const days = screen.getAllByLabelText('Days a year, required');
    await fireEvent.changeText(days[1]!, '21');
    await write('After months of service, required', '6');
    await write('Most days carried over', '0');
    await write('Or afterwards, in days', '7');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/leave/policies'));
    expect(sent('post', POLICIES)).toEqual({
      leave_type_id: ANNUAL.id,
      branch_id: 'b-1',
      starts_on: '2026-12-20',
      ends_on: null,
      accrual: 'monthly',
      steps: [
        { after_months: 0, days: '15' },
        { after_months: 6, days: '21' },
      ],
      carryover_max_days: '0',
      carryover_expires_after_months: null,
      notice_days: 0,
      backdated_days: 7,
      max_days_per_request: null,
      available_after_months: 0,
      document_after_days: null,
    });
  });

  it('of a type without a balance have only limits', async () => {
    answerApi(setUpApi({ [`post ${POLICIES}`]: created(POLICY) }));
    await startApp('/leave/policies/new');
    await choose(/^Type of leave/, 'Annual');
    await pick(/^At the start of the year/);
    await choose(/^Type of leave/, 'Sickness');
    expect(screen.queryByText('Days it gives')).toBeNull();
    await pickDate('First day, required: Not chosen', new Date(2026, 11, 20));
    await write('A document for more than, in days', '0');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', POLICIES)).toHaveLength(1));
    expect(sent('post', POLICIES)).toMatchObject({
      leave_type_id: SICK.id,
      accrual: null,
      steps: [],
      document_after_days: 0,
    });
  });

  it('of this leave year change, but for their type and branch', async () => {
    answerApi(setUpApi({ [`patch ${POLICIES}/p-1`]: ok(POLICY) }));
    await startApp('/leave/policies/p-1');
    expect(await screen.findByText('Every branch')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Type of leave/ })).toBeNull();
    expect(screen.getByText('Step 2')).toBeOnTheScreen();
    await press('Remove this step');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', `${POLICIES}/p-1`)).toHaveLength(1));
    const body = sent('patch', `${POLICIES}/p-1`) as Record<string, unknown>;
    expect(body).toMatchObject({ version: 3, steps: [{ after_months: 0, days: '15' }] });
    expect([body.leave_type_id, body.branch_id]).toEqual([undefined, undefined]);
  });

  it('that began with this leave year can still change', async () => {
    const first = { ...POLICY, starts_on: YEAR.starts_on };
    answerApi(
      setUpApi({ [`get ${POLICIES}/p-1`]: ok(first), [`patch ${POLICIES}/p-1`]: ok(first) }),
    );
    await startApp('/leave/policies/p-1');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', `${POLICIES}/p-1`)).toHaveLength(1));
    const changes = { starts_on: YEAR.starts_on, accrual: 'yearly', notice_days: 2 };
    expect(sent('patch', `${POLICIES}/p-1`)).toMatchObject(changes);
  });

  it('say where nothing is carried over, and where a document is always needed', async () => {
    const strict = {
      ...POLICY,
      starts_on: '2025-01-01',
      carryover_max_days: '0.00',
      document_after_days: 0,
    };
    answerApi(setUpApi({ [`get ${POLICIES}/p-1`]: ok(strict) }));
    await startApp('/leave/policies/p-1');
    expect(await screen.findByText('Not carried over')).toBeOnTheScreen();
    expect(screen.getByText('A document for more than')).toBeOnTheScreen();
    expect(screen.getByText('0 days')).toBeOnTheScreen();
  });

  it('that began before this leave year can only end', async () => {
    const began = { ...POLICY, starts_on: '2025-01-01' };
    answerApi(
      setUpApi({ [`get ${POLICIES}/p-1`]: ok(began), [`patch ${POLICIES}/p-1`]: ok(began) }),
    );
    await startApp('/leave/policies/p-1');
    expect(await screen.findByText(/can only be given a last day/)).toBeOnTheScreen();
    expect(await button(/^First day/)).toBeDisabled();
    expect(screen.getByText(/15 days a year 21 days a year after 6 months/)).toBeOnTheScreen();
    expect(screen.getByText('Carried over up to 10 days, for 3 months')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Delete' })).toBeNull();
    expect(screen.queryByLabelText(/^Days a year/)).toBeNull();
    await pickDate('Last day: Not chosen', new Date(2026, 11, 31));
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', `${POLICIES}/p-1`)).toHaveLength(1));
    expect(sent('patch', `${POLICIES}/p-1`)).toEqual({ version: 3, ends_on: '2026-12-31' });
  });

  it('that ended before it have nothing left to change', async () => {
    const over = { ...POLICY, starts_on: '2024-01-01', ends_on: '2025-06-30' };
    answerApi(setUpApi({ [`get ${POLICIES}/p-1`]: ok(over) }));
    await startApp('/leave/policies/p-1');
    expect(await screen.findByText(/can only be given a last day/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Save' })).toBeNull();
  });

  it('are deleted, once it is clear what that takes back', async () => {
    const alert = confirmWith('Delete');
    answerApi(setUpApi({ [`delete ${POLICIES}/p-1`]: { status: 204 } }));
    await startApp('/leave/policies/p-1');
    await press('Delete');
    await waitFor(() => expect(requestsTo('delete', `${POLICIES}/p-1`)).toHaveLength(1));
    expect(alert.mock.calls[0]?.[1]).toMatch(/What it gave this year is taken back/);
  });
});

describe('the leave year', () => {
  it('begins with a month that can be changed until days are given', async () => {
    const saved = { year_start_month: 7, is_locked: false, current_year: YEAR };
    answerApi(setUpApi({ [`put ${SETTINGS}`]: ok(saved) }));
    await startApp('/leave/settings');
    expect(await screen.findByText('Leave year 1 Jan 2026 – 31 Dec 2026')).toBeOnTheScreen();
    await choose('Begins with, required: January', 'July');
    await press('Save');
    await waitFor(() => expect(requestsTo('put', SETTINGS)).toHaveLength(1));
    expect(sent('put', SETTINGS)).toEqual({ year_start_month: 7 });
  });

  it.each([
    ['once days are given', { is_locked: true }, MANAGER_GRANTS],
    ['for whoever may only see leave', { is_locked: false }, { 'leave.view': 'department' }],
  ])('stays %s', async (_why, locked, grants) => {
    const settings = { year_start_month: 4, current_year: YEAR, ...locked };
    answerApi(setUpApi({ [`get ${SETTINGS}`]: ok(settings) }, grants as Record<string, string>));
    await startApp('/leave/settings');
    expect(await button('Begins with, required: April')).toBeDisabled();
    expect(screen.queryByRole('button', { name: 'Save' })).toBeNull();
  });
});
