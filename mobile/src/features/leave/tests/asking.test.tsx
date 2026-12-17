import { INSTANCE, syntheticApproval } from '@tests/utils/approvals';
import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { pickDate } from '@tests/utils/datePicker';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import {
  account,
  ANNUAL,
  ANNUAL_BALANCE,
  CASUAL,
  entry,
  LEAVE,
  MANAGER_GRANTS,
  ME,
  NOW,
  PREVIEW,
  SICK,
  SICK_BALANCE,
  worker,
} from './leaveFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const REQUESTS = '/leave-requests';
const PREVIEWS = '/leave-requests/actions/preview';
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const bodies = (url: string) =>
  requestsTo('post', url).map(({ data }) => JSON.parse(String(data)) as Record<string, unknown>);
const button = (name: string | RegExp) => screen.findByRole('button', { name });
const press = async (name: string | RegExp) => fireEvent.press(await button(name));
const day = (date: number) => new Date(2026, 11, date);
const type = (label: string, text: string) =>
  fireEvent.changeText(screen.getByLabelText(label), text);
const choose = async (field: string | RegExp, option: string) => {
  await press(field);
  await press(option);
};
/** Lets what was typed settle, so the preview is asked for. */
const settle = () => act(async () => jest.advanceTimersByTime(500));

function leaveApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  bootstrap: MockAnswer = worker(),
) {
  return apiRoutes(
    {
      'get /me/leave-balances': ok(account()),
      'get /request-catalog': ok({ items: [] }),
      [`get ${REQUESTS}/l-1`]: ok(LEAVE),
      [`post ${PREVIEWS}`]: ok(PREVIEW),
      [`get ${INSTANCE}`]: ok(syntheticApproval('in_review')),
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

describe("one's own leave", () => {
  it('shows what is left of each type, and what comes of it', async () => {
    answerApi(leaveApi());
    const router = await startApp('/leave');
    expect(await screen.findByText('18.5 days left')).toBeOnTheScreen();
    expect(
      screen.getByText('2 days waiting for a decision · 1.5 days to take by 31 Dec 2026'),
    ).toBeOnTheScreen();
    expect(screen.getByText("No balance: it isn't counted")).toBeOnTheScreen();
    // Nothing of the team, and nothing to set up.
    expect(screen.queryByRole('button', { name: 'Leave balances' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Leave policies' })).toBeNull();
    await press('Leave requests');
    await waitFor(() => expect(router.getPathname()).toBe('/leave/requests'));
  });

  it('opens a balance with the entries it is the sum of', async () => {
    const usage = entry({
      id: 'x-2',
      kind: 'usage',
      effective_on: '2026-12-20',
      days: '-2.50',
      leave_request: { id: 'l-1', number: 'LV-2026-0001' },
    });
    const given = entry({ kind: 'adjustment', days: '1.00', reason: 'Worked on a holiday' });
    answerApi(leaveApi({ 'get /me/leave-ledger-entries': page([usage, given]) }));
    const router = await startApp('/leave');
    await press(/^Annual/);
    expect(await screen.findByText('Leave year 1 Jan 2026 – 31 Dec 2026')).toBeOnTheScreen();
    expect(screen.getByText('18.5 days left')).toBeOnTheScreen();
    expect(screen.getByText('From last year')).toBeOnTheScreen();
    expect(screen.getByText('3 days')).toBeOnTheScreen();
    expect(screen.getByText('5.5 days')).toBeOnTheScreen();
    // What is nothing is left out, except what was given and taken.
    expect(screen.queryByText('Lapsed')).toBeNull();
    expect(screen.queryByText('Adjusted by HR')).toBeNull();
    expect(await screen.findByText('+1 day')).toBeOnTheScreen();
    expect(screen.getByText(/Worked on a holiday/)).toBeOnTheScreen();
    expect(requestsTo('get', '/me/leave-ledger-entries')[0]?.params).toMatchObject({
      leave_type_id: ANNUAL.id,
    });
    expect(requestsTo('get', '/leave-ledger-entries')).toHaveLength(0);
    await press(/LV-2026-0001/);
    await waitFor(() => expect(router.getPathname()).toBe('/leave/requests/l-1'));
  });

  it('is nothing for somebody who only runs the system', async () => {
    const nobody = { 'get /me/leave-balances': { status: 404, data: envelope('not_found') } };
    answerApi(leaveApi(nobody));
    await startApp('/leave');
    expect(await screen.findByText('No leave of your own')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Ask for leave' })).toBeNull();
  });

  it('leaves a manager who is no employee the team', async () => {
    const nobody = { 'get /me/leave-balances': { status: 404, data: envelope('not_found') } };
    answerApi(leaveApi(nobody, worker(MANAGER_GRANTS)));
    await startApp('/leave');
    await waitFor(() => expect(screen.queryByText('My leave')).toBeNull());
    expect(await button('Who is away')).toBeOnTheScreen();
    expect(screen.queryByText('No leave of your own')).toBeNull();
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Ask for leave' })).toBeNull());
    expect(screen.getByRole('button', { name: 'Leave policies' })).toBeOnTheScreen();
  });

  it('needs the module', async () => {
    answerApi(leaveApi({}, worker({}, ['leave'])));
    await startApp('/leave');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', '/me/leave-balances')).toHaveLength(0);
  });
});

describe('asking for leave', () => {
  it('shows what it would come to, and sends it', async () => {
    answerApi(leaveApi({ [`post ${REQUESTS}`]: { status: 201, data: LEAVE } }));
    const router = await startApp('/leave/requests/new');
    await choose(/^Type of leave/, 'Annual');
    // There is nothing to work out yet.
    expect(requestsTo('post', PREVIEWS)).toHaveLength(0);
    expect(screen.queryByText('What it comes to')).toBeNull();
    await pickDate('First day, required: Not chosen', day(20));
    // It is one day until another last day is chosen.
    expect(await button('Last day, required: 20 Dec 2026')).toBeOnTheScreen();
    expect(screen.getByRole('radio', { name: 'The morning' })).toBeOnTheScreen();
    await pickDate('Last day, required: 20 Dec 2026', day(22));
    expect(screen.queryByRole('radio', { name: 'The morning' })).toBeNull();
    const midday = screen.getByRole('switch', { name: 'Starts at midday on the first day' });
    await fireEvent(midday, 'valueChange', true);
    await settle();
    expect(await screen.findByText('2.5 days')).toBeOnTheScreen();
    expect(screen.getByText('16.5 days, then 14 days')).toBeOnTheScreen();
    await waitFor(() =>
      expect(bodies(PREVIEWS).at(-1)).toEqual({
        leave_type_id: ANNUAL.id,
        starts_on: '2026-12-20',
        ends_on: '2026-12-22',
        starts_midday: true,
        ends_midday: false,
        has_document: false,
        leave_request_id: null,
      }),
    );

    await type('Reason', 'A family visit');
    await press('Send for approval');
    await waitFor(() => expect(router.getPathname()).toBe('/leave/requests/l-1'));
    expect(bodies(REQUESTS)).toEqual([
      {
        leave_type_id: ANNUAL.id,
        starts_on: '2026-12-20',
        ends_on: '2026-12-22',
        starts_midday: true,
        ends_midday: false,
        reason: 'A family visit',
        file_ids: [],
        request_type_id: null,
      },
    ]);
    expect(requestsTo('post', REQUESTS)[0]?.headers?.['Idempotency-Key']).toBeTruthy();
  });

  it('says why it would be refused, and what could be instead', async () => {
    const refusal = {
      code: 'leave_notice',
      message: 'Ask for this leave earlier.',
      field: 'starts_on',
      params: { min: '2026-12-30' },
    };
    answerApi(leaveApi({ [`post ${PREVIEWS}`]: ok({ ...PREVIEW, effects: [], refusal }) }));
    await startApp('/leave/requests/new');
    await choose(/^Type of leave/, 'Annual');
    await pickDate('First day, required: Not chosen', day(20));
    await settle();
    expect(
      await screen.findByText('Ask for this leave earlier. The earliest day is 30 Dec 2026.'),
    ).toBeOnTheScreen();
    // The API decides, so it can still be sent.
    expect(await button('Send for approval')).toBeEnabled();
  });

  it('says which leave year each part of it is taken from', async () => {
    const [first] = PREVIEW.effects;
    const next = { ...first, effective_on: '2027-01-01', before: '21.00', after: '20.00' };
    // Another type that it is taken off as well, though only from the second day on.
    const casual = { ...first, leave_type: CASUAL, effective_on: '2026-12-21' };
    const effects = [first, casual, next];
    answerApi(leaveApi({ [`post ${PREVIEWS}`]: ok({ ...PREVIEW, effects }) }));
    await startApp('/leave/requests/new');
    await choose(/^Type of leave/, 'Annual');
    await pickDate('First day, required: Not chosen', day(31));
    await settle();
    expect(await screen.findByText('Annual, from 1 Jan 2027')).toBeOnTheScreen();
    expect(screen.getByText('Casual')).toBeOnTheScreen();
    expect(screen.getAllByText('16.5 days, then 14 days')).toHaveLength(2);
    expect(screen.getByText('21 days, then 20 days')).toBeOnTheScreen();
  });

  it('offers no halves of a type without them, and says when a document is needed', async () => {
    answerApi(leaveApi());
    await startApp('/leave/requests/new');
    await choose(/^Type of leave/, 'Sickness');
    expect(await screen.findByText('Needed for more than 2 days.')).toBeOnTheScreen();
    await pickDate('First day, required: Not chosen', day(14));
    await settle();
    expect(screen.queryByRole('radio', { name: 'The morning' })).toBeNull();
    expect(bodies(PREVIEWS).at(-1)).toMatchObject({ leave_type_id: SICK.id, ends_midday: false });
  });

  it('keeps the last day with the first, and never before it', async () => {
    answerApi(leaveApi());
    await startApp('/leave/requests/new');
    await button(/^Type of leave/);
    await pickDate('First day, required: Not chosen', day(20));
    // Which halves there are is the type's to say.
    expect(screen.queryByRole('radio', { name: 'The morning' })).toBeNull();
    await pickDate('Last day, required: 20 Dec 2026', day(22));
    await pickDate('First day, required: 20 Dec 2026', day(21));
    expect(await button('Last day, required: 22 Dec 2026')).toBeOnTheScreen();
    await pickDate('First day, required: 21 Dec 2026', day(24));
    expect(await button('Last day, required: 24 Dec 2026')).toBeOnTheScreen();
  });

  it('offers no day before the first one that its rules allow', async () => {
    answerApi(leaveApi());
    await startApp('/leave/requests/new');
    await choose(/^Type of leave/, 'Annual');
    await press('First day, required: Not chosen');
    const { minimumDate } = screen.getByTestId('date-field-picker').props as {
      minimumDate?: number;
    };
    expect(new Date(minimumDate ?? 0)).toEqual(new Date(2026, 11, 16, 12));
  });

  it('works it out once its days have settled, and shows the last answer meanwhile', async () => {
    let finish: (answer: MockAnswer) => void = () => undefined;
    const second = new Promise<MockAnswer>((resolve) => {
      finish = resolve;
    });
    let asked = 0;
    answerApi(leaveApi({ [`post ${PREVIEWS}`]: () => (asked++ === 0 ? ok(PREVIEW) : second) }));
    await startApp('/leave/requests/new');
    expect(screen.queryByText('What it comes to')).toBeNull();
    await choose(/^Type of leave/, 'Annual');
    await pickDate('First day, required: Not chosen', day(20));
    await pickDate('Last day, required: 20 Dec 2026', day(22));
    expect(requestsTo('post', PREVIEWS)).toHaveLength(0);
    await settle();
    expect(await screen.findByText('2.5 days')).toBeOnTheScreen();
    expect(requestsTo('post', PREVIEWS)).toHaveLength(1);
    await pickDate('Last day, required: 22 Dec 2026', day(23));
    await settle();
    await waitFor(() => expect(requestsTo('post', PREVIEWS)).toHaveLength(2));
    expect(screen.getByText('2.5 days')).toBeOnTheScreen();
    await act(async () => finish(ok({ ...PREVIEW, days: '3.50' })));
    expect(await screen.findByText('3.5 days')).toBeOnTheScreen();
  });

  const catalog = (...names: string[]) => ({
    'get /request-catalog': ok({
      items: names.map((name) => ({
        id: name,
        name_en: name,
        name_ar: null,
        entity_type: 'leave.request',
      })),
    }),
  });

  it('asks which request it is only where there are several', async () => {
    answerApi(leaveApi(catalog('Leave')));
    await startApp('/leave/requests/new');
    await waitFor(() => expect(requestsTo('get', '/request-catalog')).toHaveLength(1));
    expect(await button(/^Type of leave/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Kind of request/ })).toBeNull();
  });

  it('is sent as the request that was chosen', async () => {
    const several = catalog('Leave', 'Leave abroad');
    answerApi(leaveApi({ ...several, [`post ${REQUESTS}`]: { status: 201, data: LEAVE } }));
    await startApp('/leave/requests/new');
    await choose(/^Type of leave/, 'Annual');
    await pickDate('First day, required: Not chosen', day(20));
    await choose(/^Kind of request/, 'Leave abroad');
    await press('Send for approval');
    await waitFor(() => expect(requestsTo('post', REQUESTS)).toHaveLength(1));
    expect(bodies(REQUESTS)[0]).toMatchObject({ request_type_id: 'Leave abroad' });
  });

  it('puts the API’s refusal on its field', async () => {
    const detail = { field: 'starts_on', code: 'out_of_range', message: 'Too early.' };
    const refused = { status: 422, data: envelope('validation_error', 'Check it.', [detail]) };
    answerApi(leaveApi({ [`post ${REQUESTS}`]: refused }));
    await startApp('/leave/requests/new');
    await press('Send for approval');
    expect(await screen.findAllByText('Fill in this field.')).toHaveLength(3);
    expect(requestsTo('post', REQUESTS)).toHaveLength(0);
    await choose(/^Type of leave/, 'Annual');
    await pickDate('First day, required: Not chosen', day(20));
    await press('Send for approval');
    expect(await screen.findByText('Too early.')).toBeOnTheScreen();
  });

  it('leaves out a type that no policy opens, and says so when there is none', async () => {
    const closed = { ...ANNUAL_BALANCE, terms: null };
    answerApi(leaveApi({ 'get /me/leave-balances': ok(account(ME, [closed, SICK_BALANCE])) }));
    await startApp('/leave');
    expect(await screen.findByText(/Can't be asked for now/)).toBeOnTheScreen();
    await press('Ask for leave');
    await press(/^Type of leave/);
    expect(await button('Sickness')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Annual' })).toBeNull();
  });

  it('has nothing to offer before HR has set it up', async () => {
    answerApi(leaveApi({ 'get /me/leave-balances': ok(account(ME, [])) }));
    await startApp('/leave/requests/new');
    expect(await screen.findByText('There is no leave you can ask for yet')).toBeOnTheScreen();
  });

  it('changes one that was returned, which is sent again as it was asked for', async () => {
    const returned = { ...LEAVE, status: 'returned' as const };
    answerApi(
      leaveApi({
        [`get ${REQUESTS}/l-1`]: ok(returned),
        [`get ${INSTANCE}`]: ok(syntheticApproval('returned')),
        [`post ${REQUESTS}/l-1/actions/resubmit`]: ok(LEAVE),
      }),
    );
    const router = await startApp('/leave/requests/l-1');
    await press('Change and send again');
    await waitFor(() => expect(router.getPathname()).toBe('/leave/requests/l-1/edit'));
    await pickDate('Last day, required: 22 Dec 2026', day(23));
    await settle();
    expect(bodies(PREVIEWS).at(-1)).toMatchObject({ leave_request_id: 'l-1' });
    await press('Send for approval');
    await waitFor(() => expect(router.getPathname()).toBe('/leave/requests/l-1'));
    expect(bodies(`${REQUESTS}/l-1/actions/resubmit`)).toEqual([
      {
        version: 4,
        leave_type_id: ANNUAL.id,
        starts_on: '2026-12-20',
        ends_on: '2026-12-23',
        starts_midday: true,
        ends_midday: false,
        reason: 'A family visit',
        file_ids: [],
      },
    ]);
  });

  it('is not offered without approvals, as there is nobody to ask', async () => {
    answerApi(leaveApi({}, worker({}, ['approvals'])));
    await startApp('/leave');
    expect(await screen.findByText('18.5 days left')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Ask for leave' })).toBeNull();
  });
});
