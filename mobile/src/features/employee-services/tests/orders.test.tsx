import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { completing, syntheticFile, uploadRoutes } from '@tests/utils/files';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { getDocumentAsync } from 'expo-document-picker';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import {
  employee,
  HR,
  MANAGER_GRANTS,
  ME,
  NOW,
  OMAR,
  order,
  WORKER_GRANTS,
} from './serviceFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const ORDERS = '/service-orders';
const ONE = `${ORDERS}/o-1`;
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const sent = (url: string) => JSON.parse(String(requestsTo('post', url)[0]?.data)) as unknown;
const button = (name: string | RegExp) => screen.findByRole('button', { name });
const press = async (name: string | RegExp) => fireEvent.press(await button(name));
const asked = () => requestsTo('get', ORDERS).at(-1)?.params as Record<string, unknown>;
/** One labelled line of the page. */
const fact = (label: string) => screen.getByText(label).parent;
const actions = () =>
  ["I'll do it", 'Take it over', 'It is done', 'Decline'].filter((name) =>
    screen.queryByRole('button', { name }),
  );

function ordersApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  grants: Record<string, string> = WORKER_GRANTS,
) {
  return apiRoutes(
    {
      [`get ${ORDERS}`]: page([order()]),
      [`get ${ONE}`]: ok(order()),
      'get /departments': page([HR]),
      ...uploadRoutes,
      ...routes,
    },
    { '/me/bootstrap': employee(grants) },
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

describe('what there is to do', () => {
  it('is what waits, then one’s own, then what is over', async () => {
    const taken = order({
      id: 'o-2',
      number: 'REQ-2026-0002',
      status: 'in_progress',
      due_on: null,
    });
    answerApi(ordersApi({ [`get ${ORDERS}`]: page([order(), { ...taken, assignee: OMAR }]) }));
    const router = await startApp('/employee-services/orders');
    const name = 'Employment letter, REQ-2026-0001 · Dana (synthetic), Due 18 Dec 2026, Waiting';
    expect(await button(name)).toBeOnTheScreen();
    expect(
      screen.getByRole('button', {
        name: 'Employment letter, REQ-2026-0002 · Dana (synthetic), Omar (synthetic), In progress',
      }),
    ).toBeOnTheScreen();
    expect(asked()).toMatchObject({ status: ['open', 'in_progress'] });
    expect(asked().assignee_user_id).toBeUndefined();

    await fireEvent.press(screen.getByRole('tab', { name: 'Mine' }));
    await waitFor(() =>
      expect(asked()).toMatchObject({ status: ['open', 'in_progress'], assignee_user_id: ME.id }),
    );
    await fireEvent.press(screen.getByRole('tab', { name: 'Closed' }));
    await waitFor(() =>
      expect(asked()).toMatchObject({ status: ['done', 'declined'], sort: '-created_at' }),
    );
    expect(asked().assignee_user_id).toBeUndefined();
    await press(name);
    await waitFor(() => expect(router.getPathname()).toBe('/employee-services/orders/o-1'));
  });

  it.each([
    ['To do', 'Nothing to do'],
    ['Mine', "You haven't taken any"],
    ['Closed', 'Nothing closed yet'],
  ])('says so when there is nothing under %s', async (tab, message) => {
    answerApi(ordersApi({ [`get ${ORDERS}`]: page([]) }));
    await startApp('/employee-services/orders');
    await fireEvent.press(await screen.findByRole('tab', { name: tab }));
    expect(await screen.findByText(message)).toBeOnTheScreen();
  });

  it('is searched by number and narrowed to a department on the server', async () => {
    answerApi(ordersApi({}, MANAGER_GRANTS));
    await startApp('/employee-services/orders');
    await press('Department: All departments');
    await press(/^Human resources/);
    await waitFor(() => expect(asked()).toMatchObject({ department_id: 'd-hr' }));
    answerApi(ordersApi({ [`get ${ORDERS}`]: page([]) }, MANAGER_GRANTS));
    await fireEvent.changeText(screen.getByLabelText('Search by number'), '0009');
    await waitFor(() => expect(asked()).toMatchObject({ department_id: 'd-hr', q: '0009' }));
    await press('Clear filters');
    // What it had shown at first.
    expect(await button(/^Employment letter, REQ-2026-0001/)).toBeOnTheScreen();
    expect(await button('Department: All departments')).toBeOnTheScreen();
  });

  it('is closed to whoever has no grant', async () => {
    answerApi(ordersApi({}, {}));
    await startApp('/employee-services/orders');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', ORDERS)).toHaveLength(0);
  });
});

describe('one order', () => {
  it('is closed to whoever has no grant', async () => {
    answerApi(ordersApi({}, {}));
    await startApp('/employee-services/orders/o-1');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', ONE)).toHaveLength(0);
  });

  it('shows what was asked for, and who does it by when', async () => {
    answerApi(ordersApi());
    await startApp('/employee-services/orders/o-1');
    expect(await screen.findByText('Addressed to')).toBeOnTheScreen();
    expect(screen.getByText('Synthetic Bank')).toBeOnTheScreen();
    expect(fact('Requested by')).toHaveTextContent(/Dana/);
    expect(fact('Done by')).toHaveTextContent(/Human resources/);
    expect(fact('Being done by')).toHaveTextContent(/Nobody yet/);
    expect(fact('To be done by')).toHaveTextContent('To be done by18 Dec 2026');
    expect(screen.queryByText('Closed')).toBeNull();
    expect(actions()).toEqual(["I'll do it", 'It is done', 'Decline']);
  });

  it('says when its day has passed, until it is done', async () => {
    const late = order({ due_on: '2026-12-15' });
    answerApi(ordersApi({ [`get ${ONE}`]: ok(late) }));
    await startApp('/employee-services/orders/o-1');
    expect(await screen.findByText('Late: due 15 Dec 2026')).toBeOnTheScreen();
  });

  it('is taken at the version shown', async () => {
    const start = `${ONE}/actions/start`;
    answerApi(
      ordersApi({
        [`post ${start}`]: ok(order({ status: 'in_progress', assignee: ME, version: 2 })),
      }),
    );
    await startApp('/employee-services/orders/o-1');
    await press("I'll do it");
    expect(await screen.findByText('It is yours now.')).toBeOnTheScreen();
    expect(sent(start)).toEqual({ version: 1 });
    await waitFor(() => expect(requestsTo('get', ONE).length).toBeGreaterThan(1));
  });

  it.each([
    [{ status: 'in_progress' as const, assignee: OMAR }, ['Take it over', 'It is done', 'Decline']],
    [{ status: 'in_progress' as const, assignee: ME }, ['It is done', 'Decline']],
    [{ can_fulfil: false }, []],
    [{ status: 'done' as const, assignee: ME, closed_at: '2026-12-15T10:00:00Z' }, []],
  ])('with %j offers %j', async (overrides, offered) => {
    answerApi(ordersApi({ [`get ${ONE}`]: ok(order(overrides)) }));
    await startApp('/employee-services/orders/o-1');
    await screen.findByText('Synthetic Bank');
    expect(actions()).toEqual(offered);
  });

  it('is declined with a reason, which is needed', async () => {
    const decline = `${ONE}/actions/decline`;
    answerApi(ordersApi({ [`post ${decline}`]: ok(order({ status: 'declined' })) }));
    await startApp('/employee-services/orders/o-1');
    await press('Decline');
    const label = await screen.findByLabelText("Why it won't be done, required");
    const confirm = () => screen.getAllByRole('button', { name: 'Decline' }).at(-1)!;
    await fireEvent.press(confirm());
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    expect(requestsTo('post', decline)).toHaveLength(0);
    await fireEvent.changeText(label, ' Out of stock (synthetic) ');
    await fireEvent.press(confirm());
    expect(await screen.findByText('Declined. Whoever asked is told.')).toBeOnTheScreen();
    expect(sent(decline)).toEqual({ version: 1, note: 'Out of stock (synthetic)' });
    expect(screen.queryByLabelText("Why it won't be done, required")).toBeNull();
    await waitFor(() => expect(requestsTo('get', ONE).length).toBeGreaterThan(1));
  });

  it('that is over says why, when, and by whom', async () => {
    const over = order({
      status: 'declined',
      assignee: OMAR,
      closed_at: '2026-12-15T10:00:00Z',
      note: 'Out of stock (synthetic)',
      files: [syntheticFile('quote')],
    });
    answerApi(ordersApi({ [`get ${ONE}`]: ok(over) }));
    await startApp('/employee-services/orders/o-1');
    expect(await screen.findByText('Out of stock (synthetic)')).toBeOnTheScreen();
    expect(screen.getByLabelText('Status: Declined')).toBeOnTheScreen();
    expect(fact('Closed')).toHaveTextContent(/15 Dec 2026/);
    // When it was due, no longer as something to keep to.
    expect(fact('To be done by')).toHaveTextContent('To be done by18 Dec 2026');
    expect(await button(/quote\.pdf/)).toBeOnTheScreen();
  });
});

describe('an order that is done', () => {
  const complete = `${ONE}/actions/complete`;

  it('hands over a note and files', async () => {
    const uri = 'file:///cache/picked/letter.pdf';
    const picked = { uri, name: 'letter.pdf', size: 10, mimeType: 'application/pdf' };
    jest.mocked(getDocumentAsync).mockResolvedValueOnce({
      canceled: false,
      assets: [{ ...picked, lastModified: 0 }],
    });
    answerApi(
      ordersApi({
        ...completing('letter.pdf'),
        [`post ${complete}`]: ok(order({ status: 'done' })),
      }),
    );
    const router = await startApp('/employee-services/orders/o-1');
    await press('It is done');
    await waitFor(() =>
      expect(router.getPathname()).toBe('/employee-services/orders/o-1/complete'),
    );
    await fireEvent.changeText(await screen.findByLabelText('Note'), 'Signed (synthetic)');
    await press('Add a file: Files');
    await press('Choose a file');
    await button('Remove letter.pdf');
    await press('It is done');
    expect(await screen.findByText('Done. Whoever asked is told.')).toBeOnTheScreen();
    expect(sent(complete)).toEqual({
      version: 1,
      note: 'Signed (synthetic)',
      file_ids: ['file-letter.pdf'],
    });
    await waitFor(() => expect(router.getPathname()).toBe('/employee-services/orders/o-1'));
    await waitFor(() => expect(requestsTo('get', ONE).length).toBeGreaterThan(1));
  });

  it('needs neither, and says what the API has against a file', async () => {
    const detail = { field: 'file_ids.0', code: 'invalid', message: 'This file is gone.' };
    const refused = {
      status: 422,
      data: envelope('validation_error', 'Check the fields.', [detail]),
    };
    answerApi(ordersApi({ [`post ${complete}`]: refused }));
    await startApp('/employee-services/orders/o-1/complete');
    await press('It is done');
    expect(await screen.findByText('This file is gone.')).toBeOnTheScreen();
    expect(sent(complete)).toEqual({ version: 1, note: null, file_ids: [] });
  });

  it('is closed to whoever only sees the orders', async () => {
    answerApi(ordersApi({}, { 'employee_services.view': 'department' }));
    await startApp('/employee-services/orders/o-1/complete');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', ONE)).toHaveLength(0);
  });
});
