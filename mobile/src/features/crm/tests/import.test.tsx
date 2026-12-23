import { getDocumentAsync } from 'expo-document-picker';
import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { completing, uploadRoutes } from '@tests/utils/files';
import { requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { router as app } from 'expo-router';
import { act, screen, waitFor } from 'expo-router/testing-library';
import { Share } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import type { CustomerImportCheck } from '../api/importsApi';
import { answerCrm, button, offered, press } from './crmApp';
import { ENGINEER, over } from './crmFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const URL = '/crm/customers/import';
const CHECK = '/customer-imports/actions/check';
const RUN = '/customer-imports';
const FILE = 'customers.csv';
const IMPORT = { name: 'Import' };
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const body = (url: string) => JSON.parse(String(requestsTo('post', url)[0]?.data)) as unknown;

const found = (overrides: Partial<CustomerImportCheck> = {}): CustomerImportCheck => ({
  customers: 1200,
  contacts: 2400,
  issue_count: 0,
  issues: [],
  ...overrides,
});
const PROBLEMS = found({
  issue_count: 2,
  issues: [
    { line: 3, column: 'segment', code: 'imports.unknown_name', message: 'No such segment.' },
    { line: 5, column: 'name_en', code: 'crm.import.details_on_later_row', message: 'Row 2.' },
  ],
});

function answerImport(routes: Record<string, MockAnswer | MockHandler> = {}) {
  answerCrm(
    {
      ...uploadRoutes,
      ...completing(FILE),
      [`post ${CHECK}`]: ok(found()),
      [`post ${RUN}`]: { status: 201, data: { customers: 1200, contacts: 2400 } },
      ...routes,
    },
    ENGINEER,
  );
}

/** Chooses a synthetic file, which is uploaded at once. */
async function addFile() {
  const asset = { uri: `file:///cache/${FILE}`, name: FILE, size: 10, lastModified: 0 };
  jest.mocked(getDocumentAsync).mockResolvedValueOnce({ canceled: false, assets: [asset] });
  await press('Add a file: CSV file');
}

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});
afterEach(async () => {
  await settleApp();
  jest.restoreAllMocks();
});

describe('importing customers', () => {
  it('is found in the CRM, checks the file, and adds them once confirmed', async () => {
    answerImport();
    const router = await startApp('/crm');
    await press('Import customers');
    await waitFor(() => expect(router.getPathname()).toBe(URL));
    expect(await screen.findByText(/^Add many customers and their contacts/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', IMPORT)).toBeNull();

    await addFile();
    expect(await screen.findByText('No problems found')).toBeOnTheScreen();
    expect(screen.getByText('Customers: 1,200. Contacts: 2,400.')).toBeOnTheScreen();
    expect(body('/files/upload-sessions')).toMatchObject({
      purpose: 'crm.import',
      content_type: 'text/csv',
    });
    expect(body(CHECK)).toEqual({ file_id: `file-${FILE}` });
    expect(requestsTo('post', CHECK)[0]?.timeout).toBe(120_000);

    const customersRead = requestsTo('get', '/customers').length;
    const alert = confirmWith('Import');
    await press('Import');
    await waitFor(() => expect(router.getPathname()).toBe('/crm/customers'));
    expect(alert.mock.calls[0]?.[1]).toMatch(/^Customers: 1,200\. Contacts: 2,400\./);
    expect(await screen.findByText('Customers imported')).toBeOnTheScreen();
    expect(body(RUN)).toEqual({ file_id: `file-${FILE}` });
    expect(requestsTo('post', RUN)[0]?.headers?.['Idempotency-Key']).toBeTruthy();
    await waitFor(() =>
      expect(requestsTo('get', '/customers').length).toBeGreaterThan(customersRead),
    );
  });

  it('says what is wrong and where, and imports nothing', async () => {
    answerImport({ [`post ${CHECK}`]: ok(PROBLEMS) });
    await startApp(URL);
    await addFile();
    expect(await screen.findByText('Problems: 2')).toBeOnTheScreen();
    expect(screen.getByText('No such segment.').parent).toHaveTextContent(/Row 3 · .*segment/);
    expect(screen.getByText(/^Correct them in the file/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', IMPORT)).toBeNull();
  });

  it('looks again when something changed since the check', async () => {
    let answer = found();
    const refused = () => {
      answer = PROBLEMS;
      return { status: 409, data: envelope('crm.import_has_problems', 'It has problems now.') };
    };
    answerImport({ [`post ${CHECK}`]: () => ok(answer), [`post ${RUN}`]: refused });
    const router = await startApp(URL);
    await addFile();
    await button('Import');
    confirmWith('Import');
    await press('Import');
    expect(await screen.findByText('It has problems now.')).toBeOnTheScreen();
    expect(await screen.findByText('Problems: 2')).toBeOnTheScreen();
    expect(router.getPathname()).toBe(URL);
  });

  it('is closed, and not offered, to whoever may not add customers', async () => {
    answerCrm({}, over('organization', 'view'));
    await startApp('/crm');
    expect(await button('Customers')).toBeOnTheScreen();
    expect(offered('Import customers')).toEqual([]);
    await act(() => app.push(URL));
    expect(await screen.findByText('No access')).toBeOnTheScreen();
  });
});

it('shares and explains the headings, the contacts apart', async () => {
  const share = jest
    .spyOn(Share, 'share')
    .mockResolvedValue({ action: 'sharedAction', activityType: undefined });
  answerImport();
  await startApp(URL);
  await press('Share the headings');
  const headings = String((share.mock.calls[0]?.[0] as { message: string }).message).split('\t');
  expect(headings).toHaveLength(21);
  expect(headings.slice(0, 3)).toEqual(['customer_ref', 'kind', 'name_en']);
  expect(headings.at(-1)).toBe('contact_mobile');

  const explained = /^The file's own name for the customer/;
  await press('What each column holds');
  expect(screen.getByText(explained).parent).toHaveTextContent(/customer_ref.* · .*needed/);
  expect(screen.getByText('The city.').parent).not.toHaveTextContent(/needed/);
  expect(screen.getByText(/^Any of these in a row adds a contact/)).toBeOnTheScreen();
  await press('Hide the columns');
  expect(screen.queryByText(explained)).toBeNull();
});
