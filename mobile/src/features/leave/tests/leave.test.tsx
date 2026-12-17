import { INSTANCE, syntheticApproval } from '@tests/utils/approvals';
import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { completing, syntheticFile, uploadRoutes } from '@tests/utils/files';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import type { MockAnswer, MockHandler } from '@tests/utils/mockTransport';
import { getDocumentAsync } from 'expo-document-picker';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { account, LEAVE, MANAGER_GRANTS, ME, NOW, SARA, worker } from './leaveFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const ONE = '/leave-requests/l-1';
const CANCEL = `${ONE}/actions/cancel`;
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const sent = (url: string) => JSON.parse(String(requestsTo('post', url)[0]?.data)) as unknown;
const button = (name: string | RegExp) => screen.findByRole('button', { name });
const press = async (name: string | RegExp) => fireEvent.press(await button(name));
/** The last of two buttons that say the same: the one in the sheet. */
const confirm = async (name: string) => {
  const buttons = await screen.findAllByRole('button', { name });
  await fireEvent.press(buttons.at(-1)!);
};
const write = (label: string, text: string) =>
  fireEvent.changeText(screen.getByLabelText(label), text);

async function attach(name: string) {
  const uri = `file:///cache/picked/${name}`;
  jest.mocked(getDocumentAsync).mockResolvedValueOnce({
    canceled: false,
    assets: [{ uri, name, size: 10, mimeType: 'application/pdf', lastModified: 0 }],
  });
  await press('Add a file: Documents');
  await press('Choose a file');
}

const APPROVED = { ...LEAVE, status: 'approved' as const, decided_at: '2026-12-16T08:30:00Z' };
const ENTERED = {
  ...APPROVED,
  id: 'l-2',
  number: 'LV-2026-0002',
  origin: 'entry' as const,
  employee: SARA,
  approval: null,
};

function leaveApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  bootstrap: MockAnswer = worker(),
) {
  return apiRoutes(
    {
      'get /me/leave-balances': ok(account()),
      [`get ${ONE}`]: ok(LEAVE),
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

describe('one leave', () => {
  it('says what it is, when, and what it is for', async () => {
    const files = [syntheticFile('certificate')];
    const request = { ...LEAVE, confidential: { ...LEAVE.confidential, files } };
    answerApi(leaveApi({ [`get ${ONE}`]: ok(request) }));
    await startApp('/leave/requests/l-1');
    expect(await screen.findByText('20 Dec 2026 – 22 Dec 2026 · from midday')).toBeOnTheScreen();
    expect(screen.getByText('2.5 days')).toBeOnTheScreen();
    expect(screen.getByText('A family visit')).toBeOnTheScreen();
    expect(screen.getByText('certificate.pdf')).toBeOnTheScreen();
    expect(screen.getByText('In review')).toBeOnTheScreen();
  });

  it('shows whoever may not know only that somebody is away', async () => {
    answerApi(
      leaveApi(
        { [`get ${ONE}`]: ok({ ...APPROVED, employee: SARA, confidential: null, approval: null }) },
        worker({ 'leave.view': 'department' }),
      ),
    );
    await startApp('/leave/requests/l-1');
    expect(await screen.findByText('Sara (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByText('Reason')).toBeNull();
    expect(screen.queryByText('Documents')).toBeNull();
    expect(screen.queryByRole('button', { name: 'Add a document' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Cancel the leave' })).toBeNull();
  });

  it('that was refused takes no more documents', async () => {
    const approval = { [`get ${INSTANCE}`]: ok(syntheticApproval('rejected')) };
    answerApi(leaveApi({ ...approval, [`get ${ONE}`]: ok({ ...LEAVE, status: 'rejected' }) }));
    await startApp('/leave/requests/l-1');
    expect(await screen.findByText('Rejected')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Add a document' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Cancel the leave' })).toBeNull();
  });

  it.each([
    ['Withdraw', 'Comment', LEAVE],
    ['Cancel the leave', 'Reason', APPROVED],
  ])('%s takes as long a reason as the API does', async (action, label, request) => {
    answerApi(leaveApi({ [`get ${ONE}`]: ok(request), [`post ${CANCEL}`]: ok(LEAVE) }));
    await startApp('/leave/requests/l-1');
    await press(action);
    await write(label, 'x'.repeat(1001));
    await confirm(action);
    expect(await screen.findByText(/^Use at most 1,?000 characters/)).toBeOnTheScreen();
    expect(requestsTo('post', CANCEL)).toHaveLength(0);
    await write(label, 'x'.repeat(1000));
    await confirm(action);
    await waitFor(() => expect(requestsTo('post', CANCEL)).toHaveLength(1));
  });

  it('in review is withdrawn by whoever asked', async () => {
    const done = { ...LEAVE, status: 'cancelled', cancelled_at: '2026-12-16T09:00:00Z' };
    answerApi(leaveApi({ [`post ${CANCEL}`]: ok(done) }));
    await startApp('/leave/requests/l-1');
    await press('Withdraw');
    await write('Comment', 'Plans changed');
    await confirm('Withdraw');
    await waitFor(() => expect(requestsTo('post', CANCEL)).toHaveLength(1));
    expect(sent(CANCEL)).toEqual({ version: 4, reason: 'Plans changed' });
    // There is nothing else to cancel until it is approved.
    expect(screen.queryByRole('button', { name: 'Cancel the leave' })).toBeNull();
  });

  it('once approved is cancelled by its employee until it begins, with or without a reason', async () => {
    const approval = { [`get ${INSTANCE}`]: ok(syntheticApproval('approved')) };
    answerApi(
      leaveApi({ ...approval, [`get ${ONE}`]: ok(APPROVED), [`post ${CANCEL}`]: ok(APPROVED) }),
    );
    await startApp('/leave/requests/l-1');
    await press('Cancel the leave');
    expect(screen.getByText(/go back to your balance/)).toBeOnTheScreen();
    await confirm('Cancel the leave');
    await waitFor(() => expect(requestsTo('post', CANCEL)).toHaveLength(1));
    expect(sent(CANCEL)).toEqual({ version: 4, reason: null });
    expect(await screen.findByText('The leave is cancelled.')).toBeOnTheScreen();
    expect(requestsTo('post', CANCEL)[0]?.headers?.['Idempotency-Key']).toBeTruthy();
  });

  it('that has begun is no longer theirs to cancel', async () => {
    answerApi(leaveApi({ [`get ${ONE}`]: ok({ ...APPROVED, starts_on: '2026-12-16' }) }));
    await startApp('/leave/requests/l-1');
    expect(await button('Add a document')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Cancel the leave' })).toBeNull();
  });

  it('is cancelled by HR at any time, who say why', async () => {
    const two = '/leave-requests/l-2';
    const begun = { ...ENTERED, starts_on: '2026-12-14' };
    answerApi(
      leaveApi(
        { [`get ${two}`]: ok(begun), [`post ${two}/actions/cancel`]: ok(begun) },
        worker(MANAGER_GRANTS),
      ),
    );
    await startApp('/leave/requests/l-2');
    expect(await screen.findByText('Entered by HR')).toBeOnTheScreen();
    expect(requestsTo('get', INSTANCE)).toHaveLength(0);
    await press('Cancel the leave');
    await confirm('Cancel the leave');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await write('Reason, required', 'Entered by mistake');
    await confirm('Cancel the leave');
    const cancel = `${two}/actions/cancel`;
    await waitFor(() => expect(requestsTo('post', cancel)).toHaveLength(1));
    expect(sent(cancel)).toEqual({ version: 4, reason: 'Entered by mistake' });
  });

  it('takes a certificate that came later', async () => {
    const add = `${ONE}/actions/add-documents`;
    answerApi(leaveApi({ ...uploadRoutes, ...completing('note.pdf'), [`post ${add}`]: ok(LEAVE) }));
    const router = await startApp('/leave/requests/l-1');
    await press('Add a document');
    await waitFor(() => expect(router.getPathname()).toBe('/leave/requests/l-1/documents'));
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    expect(requestsTo('post', add)).toHaveLength(0);
    await attach('note.pdf');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', add)).toHaveLength(1));
    expect(sent(add)).toEqual({ version: 4, file_ids: ['file-note.pdf'] });
    await waitFor(() => expect(router.getPathname()).toBe('/leave/requests/l-1'));
  });
});

it('a leave has room for ten documents', async () => {
  const files = Array.from({ length: 9 }, (_, index) => syntheticFile(`paper-${index}`));
  const request = { ...LEAVE, confidential: { ...LEAVE.confidential, files } };
  const routes = { ...uploadRoutes, ...completing('note.pdf'), [`get ${ONE}`]: ok(request) };
  answerApi(leaveApi(routes));
  await startApp('/leave/requests/l-1/documents');
  await attach('note.pdf');
  expect(await screen.findByText('note.pdf')).toBeOnTheScreen();
  await waitFor(() =>
    expect(screen.queryByRole('button', { name: 'Add a file: Documents' })).toBeNull(),
  );
});

describe('the list', () => {
  it("is one's own, and the team's for whoever may see it", async () => {
    answerApi(
      leaveApi(
        {
          'get /me/leave-requests': page([{ ...LEAVE, ends_midday: true }]),
          'get /leave-requests': page([ENTERED]),
        },
        worker({ 'leave.view': 'department' }),
      ),
    );
    const router = await startApp('/leave/requests');
    const own = await button(/^Annual/);
    expect(own).toHaveTextContent(
      /20 Dec 2026 – 22 Dec 2026 · from midday · until midday · 2.5 days/,
    );
    expect(requestsTo('get', '/leave-requests')).toHaveLength(0);
    expect(screen.getByLabelText('Search by number')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('tab', { name: "Everyone's" }));
    expect(screen.getByLabelText('Search by name or number')).toBeOnTheScreen();
    expect(await button(/^Sara \(synthetic\)/)).toHaveTextContent(
      /Annual · 20 Dec 2026.*LV-2026-0002 · entered by HR/,
    );
    await press(/^Sara/);
    await waitFor(() => expect(router.getPathname()).toBe('/leave/requests/l-2'));
  });

  it("is only one's own for everybody else", async () => {
    answerApi(leaveApi({ 'get /me/leave-requests': page([{ ...LEAVE, employee: ME }]) }));
    const router = await startApp('/leave/requests');
    expect(await button(/^Annual/)).toBeOnTheScreen();
    expect(screen.queryByRole('tab')).toBeNull();
    await press('Ask for leave');
    await waitFor(() => expect(router.getPathname()).toBe('/leave/requests/new'));
  });
});
