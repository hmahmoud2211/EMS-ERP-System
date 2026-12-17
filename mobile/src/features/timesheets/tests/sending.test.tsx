import { onlineManager } from '@tanstack/react-query';
import { INSTANCE, RECORD_APPROVAL } from '@tests/utils/approvals';
import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import type { OwnWeek } from '../api/timesheetsApi';
import {
  approval,
  DESIGN,
  entry,
  MANAGER_GRANTS,
  NOW,
  ownWeek,
  SARA,
  sheet,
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
const SUBMIT = '/timesheets/s-1/actions/submit';
const WITHDRAW = '/timesheets/s-1/actions/withdraw';
const REOPEN = '/timesheets/s-1/actions/reopen';
const SATURDAY_NIGHT = new Date('2026-12-19T17:00:00Z');
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const sent = (url: string) =>
  requestsTo('post', url).map(({ data }) => JSON.parse(String(data)) as Record<string, unknown>);
const button = (name: string | RegExp) => screen.findByRole('button', { name });
const press = async (name: string | RegExp) => fireEvent.press(await button(name));
/** Once it is known whether there is a kind of request to choose. */
const send = async () => {
  await waitFor(() =>
    expect(screen.getByRole('button', { name: 'Send for approval' })).toBeEnabled(),
  );
  await press('Send for approval');
};
const inReview = sheet({
  status: 'in_review',
  number: 'TSH-2026-00001',
  version: 4,
  approval: RECORD_APPROVAL,
});

function sendingApi(
  week: OwnWeek = ownWeek(sheet()),
  routes: Record<string, MockAnswer | MockHandler> = {},
  bootstrap = worker(),
) {
  const server = weekServer(week);
  const submit: MockHandler = () => {
    server.change(ownWeek(inReview, false));
    return ok(inReview);
  };
  return apiRoutes(
    {
      ...server.routes,
      'get /activity-codes': page([DESIGN]),
      'get /request-catalog': ok({ items: [] }),
      'get /timesheets/s-1': ok(week.timesheet),
      [`get ${INSTANCE}`]: ok(approval('in_review')),
      [`post ${SUBMIT}`]: submit,
      ...routes,
    },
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
  await settleApp();
  jest.restoreAllMocks();
});

describe('sending a week', () => {
  it('asks first while the week is not over', async () => {
    answerApi(sendingApi());
    await startApp(HERE);
    const alert = confirmWith('Cancel');
    await send();
    expect(alert).toHaveBeenCalledWith(
      'Send it before the week is over?',
      expect.any(String),
      expect.any(Array),
      expect.anything(),
    );
    expect(sent(SUBMIT)).toHaveLength(0);
    confirmWith('Send for approval');
    await send();
    await waitFor(() => expect(sent(SUBMIT)).toEqual([{ version: 3, request_type_id: null }]));
    expect(requestsTo('post', SUBMIT)[0]?.headers?.['Idempotency-Key']).toBeTruthy();
    expect(await screen.findByText('In review')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Send for approval' })).toBeNull();
    expect(screen.queryByRole('button', { name: /^Add time/ })).toBeNull();
  });

  it('goes at once on its last day', async () => {
    jest.setSystemTime(SATURDAY_NIGHT);
    answerApi(sendingApi());
    await startApp(HERE);
    const alert = confirmWith('Cancel');
    await send();
    await waitFor(() => expect(sent(SUBMIT)).toHaveLength(1));
    expect(alert).not.toHaveBeenCalled();
  });

  it('asks which kind of request it is when there are several', async () => {
    jest.setSystemTime(SATURDAY_NIGHT);
    const type = { icon: null, entity_type: 'timesheets.timesheet', name_ar: null };
    const types = [
      { ...type, id: 'rt-office', code: 'OFFICE', name_en: 'Office week' },
      { ...type, id: 'rt-site', code: 'SITE', name_en: 'Site week' },
    ];
    answerApi(sendingApi(undefined, { 'get /request-catalog': ok({ items: types }) }));
    await startApp(HERE);
    await send();
    expect(await screen.findByText('Kind of request')).toBeOnTheScreen();
    expect(sent(SUBMIT)).toHaveLength(0);
    await press('Site week');
    await waitFor(() => expect(sent(SUBMIT)).toEqual([{ version: 3, request_type_id: 'rt-site' }]));
  });

  it('keeps the kind of one that was returned', async () => {
    jest.setSystemTime(SATURDAY_NIGHT);
    const returned = sheet({ status: 'returned', version: 5, approval: RECORD_APPROVAL });
    const routes = { [`get ${INSTANCE}`]: ok(approval('returned')) };
    answerApi(sendingApi(ownWeek(returned), routes));
    await startApp(HERE);
    expect(await screen.findByText('Returned for changes')).toBeOnTheScreen();
    // It is changed right here, so nothing else opens it.
    await button('Withdraw');
    expect(screen.queryByRole('button', { name: 'Change and send again' })).toBeNull();
    await send();
    await waitFor(() => expect(sent(SUBMIT)).toEqual([{ version: 5, request_type_id: null }]));
    expect(requestsTo('get', '/request-catalog')).toHaveLength(0);
  });

  it('says why the API refuses', async () => {
    jest.setSystemTime(SATURDAY_NIGHT);
    const refused = { status: 409, data: envelope('conflict', 'Nobody can approve it.') };
    answerApi(sendingApi(undefined, { [`post ${SUBMIT}`]: refused }));
    await startApp(HERE);
    await send();
    expect(await screen.findByText('Nobody can approve it.')).toBeOnTheScreen();
    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'Send for approval' })).toBeEnabled(),
    );
  });

  it.each([
    ['nothing was entered', ownWeek(), worker()],
    ['its entries were all removed', ownWeek(sheet({ entries: [] })), worker()],
    ['there are no approvals', ownWeek(sheet()), worker({}, ['approvals'])],
  ])('is not offered when %s', async (_, week, bootstrap) => {
    answerApi(sendingApi(week, {}, bootstrap));
    await startApp(HERE);
    await button('Add time on Mon, 14 Dec 2026');
    expect(screen.queryByRole('button', { name: 'Send for approval' })).toBeNull();
  });

  it('can be taken back, to change it', async () => {
    const routes = { [`post ${WITHDRAW}`]: ok(sheet({ version: 5 })) };
    answerApi(sendingApi(ownWeek(inReview, false), routes));
    await startApp(HERE);
    await press('Withdraw');
    const buttons = await screen.findAllByRole('button', { name: 'Withdraw' });
    await fireEvent.press(buttons.at(-1)!);
    await waitFor(() => expect(sent(WITHDRAW)).toEqual([{ version: 4, comment: null }]));
    await waitFor(() => expect(requestsTo('get', WEEK).length).toBeGreaterThan(1));
  });
});

describe('a timesheet', () => {
  const others = (status: 'approved' | 'in_review') =>
    sheet({
      status,
      number: 'TSH-2026-00007',
      employee: SARA,
      approval: RECORD_APPROVAL,
      entries: [entry({ note: 'Panels' })],
    });
  const saras = (status: 'approved' | 'in_review') => ({
    'get /timesheets/s-1': ok(others(status)),
    [`get ${INSTANCE}`]: ok(approval(status, { requesterId: 'u-sara' })),
  });

  it('shows whose it is, its days, and how long they were at work', async () => {
    const days = [{ date: SUNDAY, attendance: { worked_minutes: 480 } }];
    const routes = { ...saras('in_review'), 'get /attendance-days': ok({ days }) };
    const grants = { ...MANAGER_GRANTS, 'attendance.view': 'organization' };
    answerApi(sendingApi(undefined, routes, worker(grants)));
    await startApp('/timesheets/s-1');
    expect(await screen.findByText('Sara (synthetic)')).toBeOnTheScreen();
    expect(screen.getByText('13 Dec 2026 – 19 Dec 2026')).toBeOnTheScreen();
    expect(screen.getByText('7 h 30 min in all')).toBeOnTheScreen();
    expect(screen.getByText('Engineering · Panels')).toBeOnTheScreen();
    expect(await screen.findByText('At work: 8 h')).toBeOnTheScreen();
    expect(requestsTo('get', '/attendance-days')[0]?.params).toMatchObject({
      employee_id: SARA.id,
      start_date: SUNDAY,
    });
    for (const name of ['Open again', 'Open the week', 'Withdraw', /^Add time/]) {
      expect(screen.queryByRole('button', { name })).toBeNull();
    }
  });

  it('leaves attendance out for whoever may not see it, or without that module', async () => {
    const one = { 'get /attendance-days': ok({ days: [] }) };
    answerApi(sendingApi(undefined, { ...saras('in_review'), ...one }, worker(MANAGER_GRANTS)));
    await startApp('/timesheets/s-1');
    expect(await screen.findByText('Sara (synthetic)')).toBeOnTheScreen();
    expect(requestsTo('get', '/attendance-days')).toHaveLength(0);
    expect(requestsTo('get', '/me/attendance-days')).toHaveLength(0);
  });

  it('is opened again with a reason, by whoever may', async () => {
    const routes = { ...saras('approved'), [`post ${REOPEN}`]: ok(others('approved')) };
    answerApi(sendingApi(undefined, routes, worker(MANAGER_GRANTS)));
    await startApp('/timesheets/s-1');
    await press('Open again');
    expect(await screen.findByText('Open this timesheet again?')).toBeOnTheScreen();
    const confirm = async () =>
      fireEvent.press((await screen.findAllByRole('button', { name: 'Open again' })).at(-1)!);
    await confirm();
    expect(sent(REOPEN)).toHaveLength(0);
    await fireEvent.changeText(
      screen.getByLabelText(/^Why it is opened again/),
      'Monday is missing',
    );
    await confirm();
    await waitFor(() =>
      expect(sent(REOPEN)).toEqual([{ version: 3, reason: 'Monday is missing' }]),
    );
    expect(requestsTo('post', REOPEN)[0]?.headers?.['Idempotency-Key']).toBeTruthy();
    expect(await screen.findByText('The timesheet is open again.')).toBeOnTheScreen();
  });

  it('is not opened again without the grant', async () => {
    answerApi(
      sendingApi(undefined, saras('approved'), worker({ 'timesheets.view': 'department' })),
    );
    await startApp('/timesheets/s-1');
    expect(await screen.findByText('Sara (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Open again' })).toBeNull();
  });

  it('is not opened again by the one it is of', async () => {
    const own = sheet({ status: 'approved', approval: RECORD_APPROVAL });
    const routes = { [`get ${INSTANCE}`]: ok(approval('approved')) };
    answerApi(sendingApi(ownWeek(own, false), routes, worker(MANAGER_GRANTS)));
    await startApp('/timesheets/s-1');
    expect(await screen.findByText('Test User (synthetic)')).toBeOnTheScreen();
    await waitFor(() => expect(requestsTo('get', INSTANCE).length).toBeGreaterThan(0));
    expect(await screen.findAllByText('Approved')).not.toHaveLength(0);
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Open again' })).toBeNull());
  });

  it.each([
    ['rejected', 'rejected', 'Open the week'],
    ['returned', 'returned', 'Change and send again'],
  ] as const)('leads its employee back to the week once it is %s', async (status, engine, name) => {
    const own = sheet({ status, approval: RECORD_APPROVAL });
    const routes = { [`get ${INSTANCE}`]: ok(approval(engine)) };
    answerApi(sendingApi(ownWeek(own), routes));
    const router = await startApp('/timesheets/s-1');
    await button(name);
    // One way back, not two.
    const ways = ['Open the week', 'Change and send again'];
    expect(ways.filter((way) => screen.queryByRole('button', { name: way }))).toEqual([name]);
    await press(name);
    await waitFor(() => expect(router.getPathname()).toBe(HERE));
  });

  it('says why it was opened again, on both pages', async () => {
    const again = sheet({ reopen_reason: 'Monday is missing' });
    answerApi(sendingApi(ownWeek(again)));
    const router = await startApp('/timesheets/s-1');
    expect(await screen.findByText('Monday is missing')).toBeOnTheScreen();
    await press('Open the week');
    await waitFor(() => expect(router.getPathname()).toBe(HERE));
    expect(await screen.findByText('Opened again')).toBeOnTheScreen();
  });

  it('says so when it cannot be seen', async () => {
    const none = { status: 404, data: envelope('not_found', 'Not found.') };
    answerApi(sendingApi(undefined, { 'get /timesheets/s-1': none }));
    await startApp('/timesheets/s-1');
    await waitFor(() => expect(requestsTo('get', '/timesheets/s-1')).toHaveLength(1));
    expect(await screen.findByText('Not found.')).toBeOnTheScreen();
    expect(screen.queryByText(/in all/)).toBeNull();
  });
});

describe("one's weeks so far", () => {
  it('lists them, a draft leading to its week', async () => {
    const draft = { ...sheet(), id: 's-2' };
    const mine = page([draft, inReview]);
    answerApi(sendingApi(undefined, { 'get /me/timesheets': mine }));
    const router = await startApp('/timesheets');
    await press('Timesheets');
    await waitFor(() => expect(router.getPathname()).toBe('/timesheets/list'));
    const rows = await screen.findAllByRole('button', { name: /^13 Dec 2026/ });
    expect(rows).toHaveLength(2);
    expect(rows[0]).toHaveTextContent(/Not sent yet/);
    expect(rows[1]).toHaveTextContent(/TSH-2026-00001/);
    // Only one's own: nobody else's without the grant.
    expect(screen.queryByRole('tab')).toBeNull();
    expect(requestsTo('get', '/timesheets')).toHaveLength(0);
    await fireEvent.press(rows[1]!);
    await waitFor(() => expect(router.getPathname()).toBe('/timesheets/s-1'));
  });

  it('opens the draft', async () => {
    const before = sheet({ week_starts_on: TODAY });
    answerApi(sendingApi(undefined, { 'get /me/timesheets': page([before]) }));
    const router = await startApp('/timesheets/list');
    await press(/^16 Dec 2026/);
    await waitFor(() => expect(router.getPathname()).toBe(`/timesheets/weeks/${TODAY}`));
  });

  it("shows the employees' for whoever may see them", async () => {
    const routes = {
      'get /me/timesheets': page([]),
      'get /timesheets': page([{ ...inReview, id: 's-9', employee: SARA }]),
    };
    answerApi(sendingApi(undefined, routes, worker(MANAGER_GRANTS)));
    const router = await startApp('/timesheets/list');
    expect(await screen.findByText('No timesheets')).toBeOnTheScreen();
    await fireEvent.press(await screen.findByRole('tab', { name: "Everyone's" }));
    const row = await button(/^Sara \(synthetic\)/);
    expect(row).toHaveTextContent(/13 Dec 2026 – 19 Dec 2026 · 7 h 30 min/);
    await fireEvent.press(screen.getByRole('radio', { name: 'Status: Approved' }));
    await waitFor(() =>
      expect(requestsTo('get', '/timesheets').at(-1)?.params).toMatchObject({ status: 'approved' }),
    );
    expect(screen.queryByRole('radio', { name: 'Status: Cancelled' })).toBeNull();
    expect(router.getPathname()).toBe('/timesheets/list');
  });
});
