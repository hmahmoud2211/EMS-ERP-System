import { getDocumentAsync } from 'expo-document-picker';
import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { completing, uploadRoutes } from '@tests/utils/files';
import { requestsTo } from '@tests/utils/mockApi';
import { router as app } from 'expo-router';
import { act, screen, waitFor } from 'expo-router/testing-library';
import { Share } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import type { ProductImportCheck } from '../api/importsApi';
import { answerInventory, press, sent } from './inventoryApp';
import { added, ok, READER } from './inventoryFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const FILE = 'products.csv';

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

const URL = '/inventory/products/import';
const CHECK = '/product-imports/actions/check';
const found = (overrides: Partial<ProductImportCheck> = {}): ProductImportCheck => ({
  products: 340,
  issue_count: 0,
  issues: [],
  ...overrides,
});
const answerImport = (check: ProductImportCheck) =>
  answerInventory({
    ...uploadRoutes,
    ...completing(FILE),
    [`post ${CHECK}`]: ok(check),
    'post /product-imports': added({ products: check.products }),
  });

it('is found among what is set up, checks the file, and adds the products once confirmed', async () => {
  answerImport(found());
  const router = await startApp('/inventory');
  await press('Import products');
  // Not taken for a product of that id.
  await waitFor(() => expect(router.getPathname()).toBe(URL));
  await addFile();
  expect(await screen.findByText('Products: 340.')).toBeOnTheScreen();
  expect(sent('post', '/files/upload-sessions')).toMatchObject({ purpose: 'inventory.import' });
  const alert = confirmWith('Import');
  await press('Import');
  await waitFor(() => expect(router.getPathname()).toBe('/inventory/products'));
  expect(alert.mock.calls[0]?.[1]).toMatch(/^Products: 340\./);
  expect(await screen.findByText('Products imported')).toBeOnTheScreen();
  expect(sent('post', '/product-imports')).toEqual({ file_id: `file-${FILE}` });
});

it('says what is wrong and where, and imports nothing', async () => {
  const code = 'inventory.import.rounded_number';
  const issues = [{ line: 4, column: 'barcode', code, message: 'It was rounded.' }];
  answerImport(found({ issue_count: 1, issues }));
  await startApp(URL);
  await addFile();
  expect((await screen.findByText('It was rounded.')).parent).toHaveTextContent(
    /Row 4 · .*barcode/,
  );
  expect(screen.queryByRole('button', { name: 'Import' })).toBeNull();
  expect(requestsTo('post', '/product-imports')).toHaveLength(0);
});

it('shares and explains the headings', async () => {
  const share = jest
    .spyOn(Share, 'share')
    .mockResolvedValue({ action: 'sharedAction', activityType: undefined });
  answerImport(found());
  await startApp(URL);
  await press('Share the headings');
  const headings = (share.mock.calls[0]?.[0] as { message: string }).message.split('\t');
  expect(headings).toHaveLength(12);
  await press('What each column holds');
  expect(screen.getByText('The code of its category.').parent).toHaveTextContent(/needed/);
});

it('is closed, and not offered, to whoever only reads the catalogue', async () => {
  answerInventory({}, READER);
  await startApp('/inventory');
  await screen.findByRole('button', { name: 'Products' });
  expect(screen.queryByRole('button', { name: 'Import products' })).toBeNull();
  await act(() => app.push(URL));
  expect(await screen.findByText('No access')).toBeOnTheScreen();
});
