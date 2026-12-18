import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { syntheticFile } from '@tests/utils/files';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import type { Schema } from '@/api';
import { saveSession } from '@/storage/sessionStorage';

import { answerCrm, button, choose, press, sent } from './crmApp';
import { added, CRM_ROUTES, customer, MANAGER, ME, NOW, ok, seller } from './crmFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers({ now: NOW });
});
afterEach(async () => {
  await settleApp();
  jest.restoreAllMocks();
});

// A synthetic company profile in the library (Rule §25).
const PROFILE: Schema<'DocumentListItem'> = {
  id: 'doc-1',
  number: 'DOC-2026-0001',
  title: 'Company profile (synthetic)',
  folder_id: null,
  category: null,
  confidentiality: 'internal',
  status: 'approved',
  tags: [],
  expires_on: null,
  owner: ME,
  current_version_no: 1,
  file: syntheticFile('profile'),
  version: 1,
  created_at: '2026-12-10T08:00:00Z',
  updated_at: '2026-12-10T08:00:00Z',
};
const link = (record_type = 'crm.customer', record_id = 'c-1') => ({
  id: 'k-1',
  record_type,
  record_id,
  document: PROFILE,
  created_by: ME,
  created_at: '2026-12-11T08:00:00Z',
});

const LINKS = '/document-links';
const READS = { 'documents.view': 'organization', 'documents.create': 'organization' };
const WITH_DOCUMENTS = ['crm', 'employees', 'calendar', 'settings', 'documents'];
const row = () => button(/^Company profile \(synthetic\)/);

/** The CRM's API in an organization that keeps documents. */
function answerWithDocuments(
  routes: Record<string, MockAnswer> = {},
  grants: Record<string, string> = { ...MANAGER, ...READS },
) {
  answerApi(
    apiRoutes(
      { ...CRM_ROUTES, [`get ${LINKS}`]: page([link()]), ...routes },
      { '/me/bootstrap': seller(grants, WITH_DOCUMENTS) },
    ),
  );
}

describe("a record's documents", () => {
  it('are on the customer, read for it alone, and each opens', async () => {
    answerWithDocuments();
    const router = await startApp('/crm/customers/c-1');
    await fireEvent.press(await row());
    expect(requestsTo('get', LINKS).at(-1)?.params).toMatchObject({
      record_type: 'crm.customer',
      record_id: 'c-1',
    });
    await waitFor(() => expect(router.getPathname()).toBe('/documents/doc-1'));
  });

  it('are not asked for where the organization keeps none', async () => {
    answerCrm();
    await startApp('/crm/customers/c-1');
    expect(await screen.findByText(/SYN-100-200/)).toBeOnTheScreen();
    expect(screen.queryByText('Documents')).toBeNull();
    expect(requestsTo('get', LINKS)).toHaveLength(0);
  });

  it('are taken off once confirmed, and stay in the library', async () => {
    answerWithDocuments({ [`delete ${LINKS}/k-1`]: { status: 204, data: '' } });
    const alert = confirmWith('Remove');
    await startApp('/crm/customers/c-1');
    await fireEvent(await row(), 'accessibilityAction', { nativeEvent: { actionName: 'swipe' } });
    expect(await screen.findByText('Removed from here')).toBeOnTheScreen();
    expect(requestsTo('delete', `${LINKS}/k-1`)).toHaveLength(1);
    expect(alert.mock.calls[0]?.slice(0, 2)).toEqual([
      'Remove “Company profile (synthetic)” from here?',
      'It stays in the library, for whoever reads it there.',
    ]);
  });

  it('are only read by whoever may not change the customer', async () => {
    answerWithDocuments({ 'get /customers/c-1': ok(customer({ can_update: false })) });
    await startApp('/crm/customers/c-1');
    expect(await row()).not.toHaveProp('accessibilityActions');
    expect(screen.queryByRole('button', { name: 'Add a document' })).toBeNull();
  });
});

describe('adding one', () => {
  it('takes one of the library, then the opportunity is next', async () => {
    answerWithDocuments({
      [`get ${LINKS}`]: page([]),
      'get /documents': page([PROFILE]),
      [`post ${LINKS}`]: added(link('crm.opportunity', 'o-1')),
    });
    const router = await startApp('/crm/opportunities/o-1');
    expect(await screen.findByText('No documents yet')).toBeOnTheScreen();
    await press('Add a document');
    await waitFor(() => expect(router.getPathname()).toBe('/documents/link'));
    await press('Add');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await choose(/^Document/, /^Company profile/);
    await press('Add');
    await waitFor(() => expect(router.getPathname()).toBe('/crm/opportunities/o-1'));
    expect(sent('post', LINKS)).toEqual({
      document_id: 'doc-1',
      record_type: 'crm.opportunity',
      record_id: 'o-1',
    });
    expect(await screen.findByText('The document is added')).toBeOnTheScreen();
  });

  it('says so when the document is there already', async () => {
    const detail = { field: 'document_id', code: 'taken', message: 'It is there already.' };
    answerWithDocuments({
      'get /documents': page([PROFILE]),
      [`post ${LINKS}`]: { status: 409, data: envelope('duplicate_record', 'Used.', [detail]) },
    });
    await startApp('/documents/link?recordType=crm.customer&recordId=c-1');
    await choose(/^Document/, /^Company profile/);
    await press('Add');
    expect(await screen.findByText('It is there already.')).toBeOnTheScreen();
  });

  it('can be a new one, and is only that without the library', async () => {
    answerWithDocuments({}, { ...MANAGER, 'documents.create': 'organization' });
    const router = await startApp('/crm/customers/c-1');
    await press('Add a document');
    await waitFor(() => expect(router.getPathname()).toBe('/documents/upload'));
    expect(router.getSearchParams()).toMatchObject({ recordType: 'crm.customer', recordId: 'c-1' });
  });

  it('offers a new one from the library too', async () => {
    answerWithDocuments({ 'get /documents': page([PROFILE]) });
    const router = await startApp('/documents/link?recordType=crm.customer&recordId=c-1');
    await press('Upload a new one');
    await waitFor(() => expect(router.getPathname()).toBe('/documents/upload'));
    expect(router.getSearchParams()).toMatchObject({ recordType: 'crm.customer', recordId: 'c-1' });
  });
});
