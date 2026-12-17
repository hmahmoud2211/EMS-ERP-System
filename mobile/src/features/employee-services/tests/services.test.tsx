import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { syntheticFile } from '@tests/utils/files';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { router } from 'expo-router';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import {
  employee,
  LAPTOP,
  LETTER,
  MANAGER_GRANTS,
  NOW,
  OMAR,
  order,
  ownOrder,
  WORKER_GRANTS,
} from './serviceFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const OFFERED = '/me/employee-services';
const OWN_ORDERS = '/me/service-orders';
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const button = (name: string | RegExp) => screen.findByRole('button', { name });
const press = async (name: string | RegExp) => fireEvent.press(await button(name));

const { request: filled } = order();
const request = (status: string) => ({
  ...filled,
  status,
  amount: null,
  submitted_at: '2026-12-13T07:00:00Z',
  created_at: '2026-12-13T07:00:00Z',
  updated_at: '2026-12-13T07:00:00Z',
  approval: null,
  version: 3,
});

function servicesApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  bootstrap: MockAnswer = employee(),
) {
  return apiRoutes(
    {
      [`get ${OFFERED}`]: ok({ items: [LAPTOP, LETTER] }),
      [`get ${OWN_ORDERS}`]: page([]),
      'get /generic-requests/req-1': ok(request('approved')),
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

describe('what an employee can ask for', () => {
  it('is listed by kind, and opens the form of its request', async () => {
    answerApi(servicesApi());
    const router = await startApp('/employee-services');
    const letter = await button('Employment letter, Within 2 days');
    const rows = screen.getAllByRole('button').map((row) => String(row.props.accessibilityLabel));
    expect(rows.indexOf('Employment letter, Within 2 days')).toBeLessThan(rows.indexOf('Laptop'));
    expect(screen.getByText('Letters and documents')).toBeOnTheScreen();
    expect(screen.getByText('Equipment')).toBeOnTheScreen();
    // Nothing is offered of the other kinds, and nothing is being done.
    expect(screen.queryByText('IT support')).toBeNull();
    expect(screen.queryByText('Being done for you')).toBeNull();
    await fireEvent.press(letter);
    await waitFor(() => expect(router.getPathname()).toBe('/requests/new/t-letter'));
  });

  it('says so when there is nothing', async () => {
    answerApi(servicesApi({ [`get ${OFFERED}`]: ok({ items: [] }) }));
    await startApp('/employee-services');
    expect(await screen.findByText('Nothing to ask for here yet')).toBeOnTheScreen();
    // Their own records are still a press away.
    expect(await button('Attendance')).toBeOnTheScreen();
  });

  it.each([
    ['the organization has nobody to ask', employee({}, ['approvals'])],
    ['they may not ask for anything', employee({}, [], {})],
  ])('is nothing while %s', async (_why, bootstrap) => {
    answerApi(servicesApi({}, bootstrap));
    await startApp('/employee-services');
    expect(await screen.findByText('Nothing to ask for here yet')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Employment letter/ })).toBeNull();
  });

  it('can be asked for again when it fails to load', async () => {
    const limited = envelope('rate_limited', 'Too many requests. Try again in a minute.');
    answerApi(servicesApi({ [`get ${OFFERED}`]: { status: 429, data: limited } }));
    await startApp('/employee-services');
    expect(await screen.findByText('Too many requests. Try again in a minute.')).toBeOnTheScreen();
    expect(screen.queryByText('Nothing to ask for here yet')).toBeNull();
    answerApi(servicesApi());
    await press('Try again');
    expect(await button(/^Employment letter/)).toBeOnTheScreen();
  });

  it('is closed while the module is off', async () => {
    answerApi(servicesApi({}, employee({}, ['employee_services'])));
    await startApp('/employee-services');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', OFFERED)).toHaveLength(0);
    expect(requestsTo('get', OWN_ORDERS)).toHaveLength(0);
  });
});

describe('the hub', () => {
  const SHARED = ['Employee requests to do', 'Services'];
  const OWN = ['My employee record', 'Attendance', 'Leave', 'Timesheets'];

  it.each([
    [{}, []],
    [WORKER_GRANTS, SHARED],
  ])('leads whoever has %j to what they may see', async (grants, offered) => {
    answerApi(servicesApi({}, employee(grants)));
    await startApp('/employee-services');
    await button(/^Employment letter/);
    const shown = (names: string[]) =>
      names.filter((name) => screen.queryByRole('button', { name }));
    expect(shown(SHARED)).toEqual(offered);
    // Leave and timesheets are modules that the organization doesn't use.
    expect(shown(OWN)).toEqual(['My employee record', 'Attendance']);
  });

  it('opens from Modules', async () => {
    answerApi(servicesApi());
    const router = await startApp('/work');
    await press('Employee services');
    await waitFor(() => expect(router.getPathname()).toBe('/employee-services'));
    await press('My employee record');
    await waitFor(() => expect(router.getPathname()).toBe('/profile/employment'));
  });

  it('shows what is being done, and opens the request', async () => {
    const late = ownOrder({ id: 'o-2', number: 'REQ-2026-0002', due_on: '2026-12-15' });
    answerApi(
      servicesApi({
        [`get ${OWN_ORDERS}`]: page([ownOrder({ status: 'in_progress' }), late]),
      }),
    );
    const router = await startApp('/employee-services');
    expect(await screen.findByText('Being done for you')).toBeOnTheScreen();
    expect(requestsTo('get', OWN_ORDERS)[0]?.params).toMatchObject({
      status: ['open', 'in_progress'],
    });
    expect(
      screen.getByRole('button', {
        name: 'Employment letter, REQ-2026-0002, Late: due 15 Dec 2026, Waiting',
      }),
    ).toBeOnTheScreen();
    await press('Employment letter, REQ-2026-0001, Due 18 Dec 2026, In progress');
    await waitFor(() => expect(router.getPathname()).toBe('/requests/req-1'));
  });
});

describe('the page of one’s own request', () => {
  it('brings the list up to date when sending it started something at once', async () => {
    // A letter needs no approval, so the department has it as soon as it is sent.
    let stands = 'draft';
    const send = 'post /generic-requests/req-1/actions/submit';
    answerApi(
      servicesApi({
        'get /generic-requests/req-1': () => ok(request(stands)),
        [send]: () => {
          stands = 'approved';
          return ok(request(stands));
        },
      }),
    );
    await startApp('/employee-services');
    await button(/^Employment letter/);
    const listed = () =>
      requestsTo('get', OWN_ORDERS).filter(({ params }) => (params as { status?: unknown }).status);
    expect(listed()).toHaveLength(1);
    await act(() => router.push('/requests/req-1'));
    confirmWith('Submit');
    await press('Submit');
    await waitFor(() => expect(listed()).toHaveLength(2));
  });

  it('says which department does it, and by when', async () => {
    answerApi(servicesApi({ [`get ${OWN_ORDERS}`]: page([ownOrder()]) }));
    await startApp('/requests/req-1');
    expect(await screen.findByText('What is being done')).toBeOnTheScreen();
    expect(requestsTo('get', OWN_ORDERS)[0]?.params).toMatchObject({ generic_request_id: 'req-1' });
    expect(screen.getByText('Human resources')).toBeOnTheScreen();
    expect(screen.getByText('Due 18 Dec 2026')).toBeOnTheScreen();
    expect(screen.getByLabelText('Status: Waiting')).toBeOnTheScreen();
    expect(screen.queryByText('Being done by')).toBeNull();
    expect(screen.queryByText('Note')).toBeNull();
  });

  it('shows what came of it, with the files', async () => {
    const done = ownOrder({
      status: 'done',
      assignee: OMAR,
      closed_at: '2026-12-15T10:00:00Z',
      note: 'Signed (synthetic)',
      files: [syntheticFile('letter')],
    });
    answerApi(servicesApi({ [`get ${OWN_ORDERS}`]: page([done]) }));
    await startApp('/requests/req-1');
    expect(await screen.findByText('Signed (synthetic)')).toBeOnTheScreen();
    expect(screen.getByLabelText('Status: Done')).toBeOnTheScreen();
    expect(screen.getByText('Omar (synthetic)')).toBeOnTheScreen();
    expect(screen.getByText('Closed')).toBeOnTheScreen();
    expect(await button(/letter\.pdf/)).toBeOnTheScreen();
    // It isn't due any more.
    expect(screen.queryByText(/18 Dec 2026/)).toBeNull();
  });

  it('has nothing to say of a request that only had to be approved', async () => {
    answerApi(servicesApi());
    await startApp('/requests/req-1');
    await waitFor(() => expect(requestsTo('get', OWN_ORDERS)).toHaveLength(1));
    expect(await screen.findByText('Synthetic Bank')).toBeOnTheScreen();
    expect(screen.queryByText('What is being done')).toBeNull();
  });

  it.each([
    ['in_review', employee()],
    ['approved', employee({}, ['employee_services'])],
  ])('doesn’t ask while it is %s or the module is off', async (status, bootstrap) => {
    answerApi(servicesApi({ 'get /generic-requests/req-1': ok(request(status)) }, bootstrap));
    await startApp('/requests/req-1');
    expect(await screen.findByText('Synthetic Bank')).toBeOnTheScreen();
    expect(requestsTo('get', OWN_ORDERS)).toHaveLength(0);
  });
});

it('a manager of services has their own too', async () => {
  answerApi(servicesApi({}, employee(MANAGER_GRANTS)));
  await startApp('/employee-services');
  expect(await button(/^Employment letter/)).toBeOnTheScreen();
  expect(screen.getByRole('button', { name: 'Services' })).toBeOnTheScreen();
});
