import { getDocumentAsync } from 'expo-document-picker';
import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { completing, uploadRoutes } from '@tests/utils/files';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Share } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import type { ImportCheckRead } from '../api/importsApi';
import { employeesBootstrap } from './employeeFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const URL = '/employees/import';
const CHECK = '/employee-imports/actions/check';
const RUN = '/employee-imports';
const FILE = 'people.csv';
const GRANTS = { 'employees.view': 'organization', 'employees.create': 'organization' };
const HR = employeesBootstrap({ ...GRANTS, 'employees.contracts.manage': 'organization' });
const IMPORT = { name: 'Import' };
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const body = (url: string, index = 0) =>
  JSON.parse(String(requestsTo('post', url)[index]?.data)) as unknown;
const press = async (name: string | RegExp) =>
  fireEvent.press(await screen.findByRole('button', { name }));

const found = (overrides: Partial<ImportCheckRead> = {}): ImportCheckRead => ({
  employees: 1200,
  contracts: 3,
  issue_count: 0,
  issues: [],
  ...overrides,
});
const PROBLEMS = found({
  issue_count: 240,
  issues: [
    { line: 3, column: 'department', code: 'employees.import.unknown_code', message: 'No such.' },
    { line: 4, column: null, code: 'employees.import.no_heading', message: 'Left over.' },
    { line: null, column: null, code: 'employees.import.too_large', message: 'Too large.' },
  ],
});

function importApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  bootstrap: MockAnswer = HR,
) {
  return apiRoutes(
    {
      ...uploadRoutes,
      ...completing(FILE),
      [`post ${CHECK}`]: ok(found()),
      [`post ${RUN}`]: { status: 201, data: { employees: 1200, contracts: 3 } },
      'get /employees': page([]),
      ...routes,
    },
    { '/me/bootstrap': bootstrap },
  );
}

/** Chooses the synthetic file, which is uploaded at once. */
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

describe('importing employees', () => {
  it('checks the file as soon as it is there, then adds everyone once confirmed', async () => {
    answerApi(importApi());
    const router = await startApp(URL);
    expect(await screen.findByText(/^Add many employees at once/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', IMPORT)).toBeNull();

    // A spreadsheet is never a photo, so the device's files open right away.
    await addFile();
    expect(await screen.findByText('No problems found')).toBeOnTheScreen();
    expect(screen.getByText('Employees: 1,200. Contracts: 3.')).toBeOnTheScreen();
    expect(body('/files/upload-sessions')).toMatchObject({
      purpose: 'employees.import',
      content_type: 'text/csv',
    });
    expect(body(CHECK)).toEqual({ file_id: `file-${FILE}` });
    expect(requestsTo('post', RUN)).toHaveLength(0);

    const alert = confirmWith('Import');
    await press('Import');
    await waitFor(() => expect(router.getPathname()).toBe('/employees'));
    expect(alert.mock.calls[0]?.[1]).toMatch(/^Employees: 1,200\. Contracts: 3\./);
    expect(await screen.findByText('Employees imported')).toBeOnTheScreen();
    expect(body(RUN)).toEqual({ file_id: `file-${FILE}` });
    expect(requestsTo('post', RUN)[0]?.headers?.['Idempotency-Key']).toBeTruthy();
    expect(requestsTo('post', CHECK)).toHaveLength(1);
  });

  it('adds nobody without the confirmation', async () => {
    answerApi(importApi());
    const router = await startApp(URL);
    await addFile();
    const alert = confirmWith('Cancel');
    await press('Import');
    await waitFor(() => expect(alert).toHaveBeenCalled());
    expect(requestsTo('post', RUN)).toHaveLength(0);
    expect(router.getPathname()).toBe(URL);
  });

  it('says what is wrong and where, until it is right', async () => {
    let answer = PROBLEMS;
    answerApi(importApi({ [`post ${CHECK}`]: () => ok(answer) }));
    await startApp(URL);
    await addFile();
    expect(await screen.findByText('Problems: 240')).toBeOnTheScreen();
    const problem = (message: string) => screen.getByText(message).parent;
    expect(problem('No such.')).toHaveTextContent(/Row 3 · .*department/);
    expect(problem('Left over.')).toHaveTextContent(/^Row 4Left/);
    expect(problem('Too large.')).toHaveTextContent(/^The file/);
    expect(screen.getByText('Only the first 3 of 240 are shown.')).toBeOnTheScreen();
    expect(screen.queryByRole('button', IMPORT)).toBeNull();

    // A department was missing in the app, not in the file.
    answer = found();
    await press('Check again');
    expect(await screen.findByRole('button', IMPORT)).toBeOnTheScreen();
    expect(screen.queryByText('Problems: 240')).toBeNull();
  });

  it('forgets what it found with the file', async () => {
    const all = { ...PROBLEMS, issue_count: 3 };
    answerApi(importApi({ [`post ${CHECK}`]: ok(all) }));
    await startApp(URL);
    await addFile();
    expect(await screen.findByText('Problems: 3')).toBeOnTheScreen();
    expect(screen.queryByText(/^Only the first/)).toBeNull();
    await press(`Remove ${FILE}`);
    await waitFor(() => expect(screen.queryByText('Problems: 3')).toBeNull());
  });

  it('looks again when something changed since the check', async () => {
    let answer = found();
    const code = 'employees.import_has_problems';
    const refused = () => {
      answer = PROBLEMS;
      return { status: 409, data: envelope(code, 'The file has problems now.') };
    };
    answerApi(importApi({ [`post ${CHECK}`]: () => ok(answer), [`post ${RUN}`]: refused }));
    const router = await startApp(URL);
    await addFile();
    await screen.findByRole('button', IMPORT);
    confirmWith('Import');
    await press('Import');
    expect(await screen.findByText('The file has problems now.')).toBeOnTheScreen();
    expect(await screen.findByText('Problems: 240')).toBeOnTheScreen();
    expect(router.getPathname()).toBe(URL);
  });

  it('can be tried again when it fails, without checking anew', async () => {
    const failed = { status: 403, data: envelope('permission_denied', 'Not allowed.') };
    answerApi(importApi({ [`post ${RUN}`]: failed }));
    await startApp(URL);
    await addFile();
    await screen.findByRole('button', IMPORT);
    confirmWith('Import');
    await press('Import');
    await waitFor(() => expect(requestsTo('post', RUN)).toHaveLength(1));
    expect(await screen.findByRole('button', IMPORT)).toBeOnTheScreen();
    expect(requestsTo('post', CHECK)).toHaveLength(1);
  });

  it('can be checked again when the check fails', async () => {
    let failed = true;
    const answer = () => {
      const now = failed;
      failed = false;
      return now ? { status: 403, data: envelope('permission_denied') } : ok(found());
    };
    answerApi(importApi({ [`post ${CHECK}`]: answer }));
    await startApp(URL);
    await addFile();
    await press('Try again');
    expect(await screen.findByText('No problems found')).toBeOnTheScreen();
  });

  it('is closed to whoever may not add employees', async () => {
    answerApi(importApi({}, employeesBootstrap({ 'employees.view': 'organization' })));
    await startApp(URL);
    expect(await screen.findByText('No access')).toBeOnTheScreen();
  });
});

describe('the headings', () => {
  it.each([
    ['with contracts', HR, 19, true],
    ['without contracts', employeesBootstrap(GRANTS), 13, false],
  ])('are shared and explained %s', async (_, bootstrap, count, contracts) => {
    const share = jest
      .spyOn(Share, 'share')
      .mockResolvedValue({ action: 'sharedAction', activityType: undefined });
    answerApi(importApi({}, bootstrap));
    await startApp(URL);
    await press('Share the headings');
    const headings = String((share.mock.calls[0]?.[0] as { message: string }).message).split('\t');
    expect(headings).toHaveLength(count);
    expect(headings.slice(0, 2)).toEqual(['employee_code', 'full_name_en']);
    expect(headings.includes('notice_days')).toBe(contracts);

    const explained = /^The branch's code/;
    expect(screen.queryByText(explained)).toBeNull();
    await press('What each column holds');
    expect(screen.getByText(explained).parent).toHaveTextContent(/branch.* · .*needed/);
    expect(screen.getByText('The work phone.').parent).not.toHaveTextContent(/needed/);
    expect(screen.queryByText(/^How many days' notice/) !== null).toBe(contracts);
    expect(screen.queryByText(/^Any of these in a row/) !== null).toBe(contracts);
    await press('Hide the columns');
    expect(screen.queryByText(explained)).toBeNull();
  });
});

it('is found among the settings', async () => {
  answerApi(importApi({}, adminBootstrap(GRANTS, ['settings', 'employees'])));
  const router = await startApp('/admin/settings');
  await press('Import employees');
  await waitFor(() => expect(router.getPathname()).toBe(URL));
});
