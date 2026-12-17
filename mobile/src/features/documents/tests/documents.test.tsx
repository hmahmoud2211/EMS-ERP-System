import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { previewed } from '@tests/utils/fakeFileSystem';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import {
  EDITOR,
  LISTED,
  MANAGER,
  syntheticDocument,
  syntheticFolder,
  VERSIONS,
} from './documentFixtures';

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
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;
const typing = () => act(async () => jest.advanceTimersByTime(300));

const CONTRACTS = syntheticFolder('contracts', { confidentiality: 'confidential' });
const YEAR = syntheticFolder('year', {
  parent_id: 'contracts',
  ancestors: [{ id: 'contracts', name: CONTRACTS.name, confidentiality: 'confidential' }],
});
const type = (id: string, entity_type = 'documents.document') => ({
  id,
  code: id.toUpperCase(),
  name_en: `${id} review`,
  name_ar: null,
  icon: null,
  description_en: null,
  description_ar: null,
  entity_type,
});

function documentsApi(
  document = syntheticDocument(),
  routes: Record<string, MockAnswer | MockHandler> = {},
  bootstrap = EDITOR,
) {
  return apiRoutes(
    {
      'get /documents': page([LISTED]),
      'get /documents/doc-1': ok(document),
      'get /documents/doc-1/versions': ok({ items: VERSIONS }),
      'get /document-folders': page([CONTRACTS]),
      'get /document-folders/contracts': ok(CONTRACTS),
      'get /document-folders/year': ok(YEAR),
      'get /request-catalog': ok({ items: [type('trip', 'approvals.generic_request')] }),
      'post /documents/doc-1/actions/submit': ok(document),
      ...routes,
    },
    { '/me/bootstrap': bootstrap },
  );
}

const ROW = 'Pump manual (synthetic), DOC-2026-0001 · Manuals, Expires 1 Mar 2027, Draft';

describe('the documents browser', () => {
  it('opens from Modules, shows a folder at a time, and leads into the next', async () => {
    answerApi(documentsApi());
    const router = await startApp('/work');
    await fireEvent.press(await screen.findByRole('button', { name: 'Documents' }));
    expect(await screen.findByRole('button', { name: ROW })).toBeOnTheScreen();
    expect(requestsTo('get', '/documents')[0]?.params).toMatchObject({ folder_id__isnull: true });
    expect(requestsTo('get', '/document-folders')[0]?.params).toMatchObject({
      parent_id__isnull: true,
    });
    expect(screen.queryByRole('button', { name: 'New folder' })).toBeNull();

    await fireEvent.press(
      screen.getByRole('button', { name: 'contracts (synthetic), Confidential' }),
    );
    await waitFor(() => expect(router.getPathname()).toBe('/documents/folders/contracts'));
    await waitFor(() =>
      expect(requestsTo('get', '/documents').at(-1)?.params).toMatchObject({
        folder_id: 'contracts',
      }),
    );
  });

  it('shows where a folder is, and goes back up', async () => {
    answerApi(documentsApi());
    const router = await startApp('/documents/folders/year');
    await fireEvent.press(await screen.findByRole('link', { name: 'contracts (synthetic)' }));
    await waitFor(() => expect(router.getPathname()).toBe('/documents/folders/contracts'));
  });

  it('says so when the folder is gone, rather than showing an empty one', async () => {
    const gone = { status: 404, data: envelope('not_found', 'This folder is gone.') };
    answerApi(
      documentsApi(undefined, {
        'get /documents': page([]),
        'get /document-folders': page([]),
        'get /document-folders/contracts': gone,
      }),
    );
    await startApp('/documents/folders/contracts');
    expect(await screen.findByText('This folder is gone.')).toBeOnTheScreen();
    expect(screen.queryByText(/^No documents/)).toBeNull();
  });

  it('searches everywhere, not only in the open folder', async () => {
    answerApi(documentsApi());
    await startApp('/documents/folders/contracts');
    await screen.findByRole('button', { name: ROW });
    await fireEvent.changeText(screen.getByLabelText('Search all documents'), 'pump');
    await typing();
    await waitFor(() => expect(requestsTo('get', '/documents').at(-1)?.params.q).toBe('pump'));
    expect(requestsTo('get', '/documents').at(-1)?.params).not.toHaveProperty('folder_id');
    expect(screen.queryByRole('button', { name: /^contracts/ })).toBeNull();
  });
});

describe('a document', () => {
  it('shows its files, newest first, and opens one', async () => {
    const url = 'https://storage.example.test/old?signed=secret';
    answerApi(documentsApi(undefined, { 'get /files/manual-old/download-url': ok({ url }) }));
    await startApp('/documents/doc-1');
    expect(await screen.findByText('How the pump is run.')).toBeOnTheScreen();
    expect(screen.getByText('pump, site')).toBeOnTheScreen();
    expect(await screen.findByText('New valve')).toBeOnTheScreen();
    const old = 'manual-old.pdf, Version 1 · Dana (synthetic) · 1 Nov 2026 · Approved';
    await fireEvent.press(screen.getByRole('button', { name: old }));
    await waitFor(() => expect(previewed).toEqual(['file:///cache/opened-files/manual-old.pdf']));
  });

  it('goes for approval at the version shown, once confirmed', async () => {
    const url = '/documents/doc-1/actions/submit';
    answerApi(documentsApi());
    await startApp('/documents/doc-1');
    const alert = confirmWith('Cancel');
    await fireEvent.press(await screen.findByRole('button', { name: 'Send for approval' }));
    expect(alert).toHaveBeenCalledTimes(1);
    expect(requestsTo('post', url)).toHaveLength(0);

    alert.mockRestore();
    confirmWith('Send for approval');
    await fireEvent.press(screen.getByRole('button', { name: 'Send for approval' }));
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({ version: 5 });
    expect(requestsTo('post', url)[0]?.headers.get('Idempotency-Key')).toBeTruthy();
  });

  it('asks which approval it needs when there are several', async () => {
    const items = [type('safety'), type('quality'), type('trip', 'approvals.generic_request')];
    answerApi(documentsApi(undefined, { 'get /request-catalog': ok({ items }) }));
    await startApp('/documents/doc-1');
    await waitFor(() => expect(requestsTo('get', '/request-catalog')).toHaveLength(1));
    await fireEvent.press(await screen.findByRole('button', { name: 'Send for approval' }));
    expect(screen.queryByRole('button', { name: 'trip review' })).toBeNull();
    await fireEvent.press(await screen.findByRole('button', { name: 'quality review' }));
    const url = '/documents/doc-1/actions/submit';
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({ version: 5, request_type_id: 'quality' });
  });

  it('offers only what its status and the API allow', async () => {
    const approval = {
      workflow_instance_id: 'inst-1',
      status: 'in_review' as const,
      current_step_order: 1,
      submitted_at: '2026-12-02T09:00:00Z',
      completed_at: null,
    };
    const inReview = syntheticDocument({ status: 'in_review', approval });
    answerApi(documentsApi(inReview));
    await startApp('/documents/doc-1');
    expect(await screen.findByRole('button', { name: 'Who opened it' })).toBeOnTheScreen();
    for (const name of ['Edit details', 'New version', 'Archive', 'Delete']) {
      expect(screen.queryByRole('button', { name })).toBeNull();
    }
    // The user isn't in the approval, so nothing says it may be withdrawn.
    expect(screen.queryByRole('button', { name: 'Withdraw from approval' })).toBeNull();
  });

  it('gives a reader nothing to do', async () => {
    answerApi(documentsApi(syntheticDocument({ can_update: false, can_delete: false })));
    await startApp('/documents/doc-1');
    expect(await screen.findByText('How the pump is run.')).toBeOnTheScreen();
    expect(screen.queryByText('Actions')).toBeNull();
  });

  it('is withdrawn with a comment once returned', async () => {
    answerApi(
      documentsApi(syntheticDocument({ status: 'returned' }), {
        'post /documents/doc-1/actions/withdraw': ok(syntheticDocument()),
      }),
    );
    await startApp('/documents/doc-1');
    await fireEvent.press(await screen.findByRole('button', { name: 'Withdraw from approval' }));
    await fireEvent.changeText(screen.getByLabelText('Comment'), 'Wrong file');
    const buttons = screen.getAllByRole('button', { name: 'Withdraw from approval' });
    await fireEvent.press(buttons.at(-1)!);
    const url = '/documents/doc-1/actions/withdraw';
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({ version: 5, comment: 'Wrong file' });
  });

  it('is deleted for good once confirmed', async () => {
    confirmWith('Delete');
    answerApi(documentsApi(undefined, { 'delete /documents/doc-1': { status: 204 } }));
    const router = await startApp('/documents/doc-1');
    await fireEvent.press(await screen.findByRole('button', { name: 'Delete' }));
    await waitFor(() => expect(requestsTo('delete', '/documents/doc-1')).toHaveLength(1));
    await waitFor(() => expect(router.getPathname()).toBe('/documents'));
  });

  it('says who opened it', async () => {
    const download = {
      id: 'd-1',
      version_no: 2,
      file_name: 'manual.pdf',
      user: null,
      occurred_at: '2026-12-03T09:00:00Z',
    };
    answerApi(documentsApi(undefined, { 'get /documents/doc-1/downloads': page([download]) }));
    await startApp('/documents/doc-1');
    await fireEvent.press(await screen.findByRole('button', { name: 'Who opened it' }));
    expect(await screen.findByText('Version 2 · manual.pdf')).toBeOnTheScreen();
    expect(screen.getByText('Someone')).toBeOnTheScreen();
  });

  it('takes a retention policy from its administrator', async () => {
    const policy = { id: 'policy-1', code: 'YEAR', name_en: 'One year', name_ar: null };
    answerApi(
      documentsApi(
        undefined,
        {
          'get /retention-policies': page([policy]),
          'post /documents/doc-1/actions/set-retention-policy': ok(syntheticDocument()),
        },
        MANAGER,
      ),
    );
    await startApp('/documents/doc-1/retention');
    await fireEvent.press(
      await screen.findByRole('button', { name: 'Retention policy: Not chosen' }),
    );
    await fireEvent.press(await screen.findByRole('button', { name: /^One year/ }));
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    const url = '/documents/doc-1/actions/set-retention-policy';
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({ version: 5, retention_policy_id: 'policy-1' });
  });
});
