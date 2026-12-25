import { getDocumentAsync } from 'expo-document-picker';
import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { completing, uploadRoutes } from '@tests/utils/files';
import { requestsTo } from '@tests/utils/mockApi';
import { router as app } from 'expo-router';
import { act, screen, waitFor } from 'expo-router/testing-library';
import { Share } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import type { SupplierImportCheck } from '../api/importsApi';
import { answerProcurement, press, sent } from './procurementApp';
import { added, ok } from './procurementFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const FILE = 'suppliers.csv';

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

const URL = '/procurement/suppliers/import';
const CHECK = '/supplier-imports/actions/check';
const found = (overrides: Partial<SupplierImportCheck> = {}): SupplierImportCheck => ({
  suppliers: 60,
  contacts: 85,
  issue_count: 0,
  issues: [],
  ...overrides,
});
const answerImport = (check: SupplierImportCheck) =>
  answerProcurement({
    ...uploadRoutes,
    ...completing(FILE),
    [`post ${CHECK}`]: ok(check),
    'post /supplier-imports': added({ suppliers: check.suppliers, contacts: check.contacts }),
  });

it('is found among the suppliers, checks the file, and adds them once confirmed', async () => {
  answerImport(found());
  const router = await startApp('/procurement');
  await press('Import suppliers');
  // Not taken for a supplier of that id.
  await waitFor(() => expect(router.getPathname()).toBe(URL));
  expect(screen.getByText(/They come in as not reviewed/)).toBeOnTheScreen();
  await addFile();
  expect(await screen.findByText('Suppliers: 60. Contacts: 85.')).toBeOnTheScreen();
  expect(sent('post', '/files/upload-sessions')).toMatchObject({ purpose: 'procurement.import' });
  confirmWith('Import');
  await press('Import');
  await waitFor(() => expect(router.getPathname()).toBe('/procurement/suppliers'));
  expect(await screen.findByText('Suppliers imported')).toBeOnTheScreen();
  expect(sent('post', '/supplier-imports')).toEqual({ file_id: `file-${FILE}` });
});

it('says what is wrong and where, and imports nothing', async () => {
  const code = 'invalid_reference';
  const issues = [{ line: 2, column: 'categories', code, message: 'No such category.' }];
  answerImport(found({ issue_count: 1, issues }));
  await startApp(URL);
  await addFile();
  const problem = await screen.findByText('No such category.');
  expect(problem.parent).toHaveTextContent(/Row 2 · .*categories/);
  expect(screen.queryByRole('button', { name: 'Import' })).toBeNull();
  expect(requestsTo('post', '/supplier-imports')).toHaveLength(0);
});

it('has no heading for a bank account', async () => {
  const share = jest
    .spyOn(Share, 'share')
    .mockResolvedValue({ action: 'sharedAction', activityType: undefined });
  answerImport(found());
  await startApp(URL);
  await press('Share the headings');
  const headings = (share.mock.calls[0]?.[0] as { message: string }).message.split('\t');
  expect(headings).toHaveLength(23);
  expect(headings.filter((heading) => /bank|iban/.test(heading))).toEqual([]);
});

it('is closed, and not offered, to whoever only reads suppliers', async () => {
  answerProcurement({}, { 'procurement.view': 'organization' });
  await startApp('/procurement');
  await screen.findByRole('button', { name: 'Suppliers' });
  expect(screen.queryByRole('button', { name: 'Import suppliers' })).toBeNull();
  await act(() => app.push(URL));
  expect(await screen.findByText('No access')).toBeOnTheScreen();
});
