import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert, type AlertButton } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import {
  APPROVAL,
  CATALOG,
  DANA,
  DELEGATION,
  EMPLOYEE,
  EMPLOYEE_GRANTS,
  INSTANCE,
  ME,
  OMAR,
  TASK,
  TASK_DETAIL,
} from './approvalFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const body = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;
const COLLEAGUE = {
  id: 'emp-omar',
  user_id: OMAR.id,
  full_name_en: 'Omar Nabil (synthetic)',
  full_name_ar: null,
  department: { id: 'd-1', code: 'PRJ', name_en: 'Projects', name_ar: null },
};

function approvalsApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  bootstrap: MockAnswer = EMPLOYEE,
) {
  return apiRoutes(
    {
      'get /generic-requests': page([]),
      'get /request-catalog': ok({ items: CATALOG }),
      'get /approval-tasks': page([TASK]),
      'get /approval-tasks/pending-count': ok({ pending: 120 }),
      'get /approval-tasks/task-1': ok(TASK_DETAIL),
      'get /approval-tasks/unassigned': page([{ ...TASK, assignee: null }]),
      'get /workflow-instances': page([INSTANCE]),
      'get /workflow-instances/inst-1': ok(APPROVAL),
      'get /approval-delegations': page([DELEGATION]),
      'get /employee-directory': page([COLLEAGUE]),
      ...routes,
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('the approval inbox', () => {
  it('shows what waits, with the count on the tab, and opens a decision', async () => {
    answerApi(approvalsApi());
    const router = await startApp('/requests');
    const tab = await screen.findByRole('button', { name: 'Requests, 120 waiting' });
    expect(tab).toBeOnTheScreen();
    expect(screen.getByText('99+')).toBeOnTheScreen();

    await fireEvent.press(screen.getByRole('tab', { name: 'To approve, 120' }));
    const row = await screen.findByRole('button', { name: /^Trip approval, REQ-2026-0001, Dana/ });
    expect(requestsTo('get', '/approval-tasks')[0]?.params).toMatchObject({ status: 'pending' });
    await fireEvent.press(row);
    await waitFor(() => expect(router.getPathname()).toBe('/requests/tasks/task-1'));
  });

  it('marks a late decision, and says whom it is for', async () => {
    const late = { ...TASK, due_at: '2026-01-01T09:00:00Z', on_behalf_of: DANA };
    answerApi(approvalsApi({ 'get /approval-tasks': page([late]) }));
    await startApp('/requests');
    await fireEvent.press(await screen.findByRole('tab', { name: /^To approve/ }));
    expect(
      await screen.findByRole('button', { name: /for Dana \(synthetic\).*Overdue$/ }),
    ).toBeOnTheScreen();
  });

  it('offers only the views the user may open', async () => {
    answerApi(
      approvalsApi({}, adminBootstrap({ 'approvals.requests.view': 'all' }, ['approvals'])),
    );
    const router = await startApp('/requests');
    await fireEvent.press(await screen.findByRole('button', { name: /^Trip approval/ }));
    await waitFor(() => expect(router.getPathname()).toBe('/requests/approvals/inst-1'));
    expect(screen.queryByRole('tab')).toBeNull();
    expect(requestsTo('get', '/approval-tasks/pending-count')).toHaveLength(0);
  });
});

// An open sheet's button comes before the footer's of the same name.
describe('a decision', () => {
  const act = (name: string) => `/approval-tasks/task-1/actions/${name}`;

  it('approves with an optional comment, once', async () => {
    answerApi(
      approvalsApi({ [`post ${act('approve')}`]: ok({ ...TASK_DETAIL, status: 'approved' }) }),
    );
    await startApp('/requests/tasks/task-1');
    expect(await screen.findByText('Aswan')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Approve' }));
    expect(screen.getByRole('header', { name: 'Approve this?' })).toBeOnTheScreen();
    await fireEvent.press(screen.getAllByRole('button', { name: 'Approve' })[0]!);
    await waitFor(() => expect(requestsTo('post', act('approve'))).toHaveLength(1));
    expect(body('post', act('approve'))).toEqual({ comment: null });
  });

  it('rejects only with a reason, which a retry sends under the same key', async () => {
    let failed = false;
    answerApi(
      approvalsApi({
        [`post ${act('reject')}`]: () => {
          if (failed) return ok({ ...TASK_DETAIL, status: 'rejected' });
          failed = true;
          return { status: 503, data: envelope('unavailable', 'Try later.') };
        },
      }),
    );
    await startApp('/requests/tasks/task-1');
    await fireEvent.press(await screen.findByRole('button', { name: 'Reject' }));
    const confirm = () => fireEvent.press(screen.getAllByRole('button', { name: 'Reject' })[0]!);
    await confirm();
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Comment, required'), 'Too costly');
    await confirm();
    expect(await screen.findByText('Try later.')).toBeOnTheScreen();
    await confirm();
    await waitFor(() => expect(requestsTo('post', act('reject'))).toHaveLength(2));
    const keys = requestsTo('post', act('reject')).map((r) => r.headers.get('Idempotency-Key'));
    expect(keys[0]).toBeTruthy();
    expect(keys[1]).toBe(keys[0]);
    expect(body('post', act('reject'))).toEqual({ comment: 'Too costly' });
  });

  it('is handed over to a colleague who can sign in', async () => {
    answerApi(approvalsApi({ [`post ${act('delegate')}`]: ok(TASK_DETAIL) }));
    await startApp('/requests/tasks/task-1');
    await fireEvent.press(await screen.findByRole('button', { name: 'Hand over' }));
    await fireEvent.press(screen.getByRole('button', { name: 'Person, required: Not chosen' }));
    await fireEvent.press(await screen.findByRole('button', { name: /^Omar Nabil/ }));
    expect(requestsTo('get', '/employee-directory')[0]?.params).toMatchObject({
      user_id__isnull: false,
    });
    await fireEvent.press(screen.getAllByRole('button', { name: 'Hand over' }).at(-1)!);
    await waitFor(() => expect(requestsTo('post', act('delegate'))).toHaveLength(1));
    expect(body('post', act('delegate'))).toEqual({ user_id: OMAR.id, comment: null });
  });

  it('goes back to what still waits once decided, but not after a comment', async () => {
    const decided = { ...TASK_DETAIL, status: 'approved' };
    answerApi(
      approvalsApi({
        [`post ${act('comment')}`]: ok(TASK_DETAIL),
        [`post ${act('approve')}`]: ok(decided),
      }),
    );
    const router = await startApp('/requests');
    await fireEvent.press(await screen.findByRole('tab', { name: /^To approve/ }));
    await fireEvent.press(await screen.findByRole('button', { name: /^Trip approval/ }));
    await fireEvent.press(await screen.findByRole('button', { name: 'Add a comment' }));
    await fireEvent.changeText(screen.getByLabelText('Comment, required'), 'Which hotel?');
    await fireEvent.press(screen.getAllByRole('button', { name: 'Add a comment' }).at(-1)!);
    await waitFor(() => expect(requestsTo('post', act('comment'))).toHaveLength(1));
    expect(router.getPathname()).toBe('/requests/tasks/task-1');

    await fireEvent.press(await screen.findByRole('button', { name: 'Approve' }));
    await fireEvent.press(screen.getAllByRole('button', { name: 'Approve' })[0]!);
    await waitFor(() => expect(router.getPathname()).toBe('/requests'));
  });

  it('is handed over only by someone who may look up colleagues', async () => {
    const grants = { 'approvals.tasks.act': 'organization' };
    answerApi(approvalsApi({}, adminBootstrap(grants, ['approvals'])));
    await startApp('/requests/tasks/task-1');
    expect(await screen.findByRole('button', { name: 'Return for changes' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Hand over' })).toBeNull();
  });

  it('leads to the record it is about, when that has a page of its own', async () => {
    const instance = {
      ...INSTANCE,
      entity_type: 'documents.document',
      entity_id: 'doc-1',
      reference: 'DOC-2026-0001',
    };
    const task = { ...TASK_DETAIL, instance, generic_request: null };
    answerApi(approvalsApi({ 'get /approval-tasks/task-1': ok(task) }));
    const router = await startApp('/requests/tasks/task-1');
    await fireEvent.press(await screen.findByRole('button', { name: 'Open DOC-2026-0001' }));
    await waitFor(() => expect(router.getPathname()).toBe('/documents/doc-1'));
  });

  it('offers nothing once decided', async () => {
    const decided = { ...TASK_DETAIL, status: 'approved' };
    answerApi(approvalsApi({ 'get /approval-tasks/task-1': ok(decided) }));
    await startApp('/requests/tasks/task-1');
    expect(await screen.findByText('Aswan')).toBeOnTheScreen();
    for (const name of ['Approve', 'Reject', 'Return for changes', 'Hand over']) {
      expect(screen.queryByRole('button', { name })).toBeNull();
    }
  });
});

describe('approvals without an approver', () => {
  it('assigns one to someone', async () => {
    const grants = { ...EMPLOYEE_GRANTS, 'approvals.workflows.manage': 'organization' };
    const url = '/approval-tasks/task-1/actions/reassign';
    answerApi(
      approvalsApi({ [`post ${url}`]: ok(TASK_DETAIL) }, adminBootstrap(grants, ['approvals'])),
    );
    await startApp('/requests/unassigned');
    await fireEvent.press(await screen.findByRole('button', { name: /^Trip approval/ }));
    await fireEvent.press(screen.getByRole('button', { name: 'Person, required: Not chosen' }));
    await fireEvent.press(await screen.findByRole('button', { name: /^Omar Nabil/ }));
    await fireEvent.press(screen.getByRole('button', { name: 'Assign' }));
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(body('post', url)).toEqual({ user_id: OMAR.id, comment: null });
  });

  it('is closed to everyone else', async () => {
    answerApi(approvalsApi());
    await startApp('/requests/unassigned');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', '/approval-tasks/unassigned')).toHaveLength(0);
  });
});

describe('delegations', () => {
  it('ends one’s own once confirmed, but not one received', async () => {
    jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons?: AlertButton[]) => {
      buttons?.find((button) => button.text === 'End delegation')?.onPress?.();
    });
    const received = { ...DELEGATION, id: 'del-2', delegator: DANA, delegate: ME };
    const url = '/approval-delegations/del-1/actions/revoke';
    answerApi(
      approvalsApi({
        'get /approval-delegations': page([DELEGATION, received]),
        [`post ${url}`]: ok({ ...DELEGATION, revoked_at: '2026-12-15T00:00:00Z' }),
      }),
    );
    await startApp('/requests/delegations');
    const mine = /^Omar \(synthetic\) decides for Test User.*Only Business trip, Running$/;
    await fireEvent.press(await screen.findByRole('button', { name: mine }));
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(screen.getByText(/^Test User \(synthetic\) decides for Dana/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Test User/ })).toBeNull();
  });

  it('lets only whoever manages them choose whose approvals', async () => {
    answerApi(approvalsApi());
    await startApp('/requests/delegations/new');
    const delegate = 'Who decides, required: Not chosen';
    expect(await screen.findByRole('button', { name: delegate })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Whose approvals/ })).toBeNull();
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findAllByText('Fill in this field.')).toHaveLength(2);
    expect(requestsTo('post', '/approval-delegations')).toHaveLength(0);
  });
});
