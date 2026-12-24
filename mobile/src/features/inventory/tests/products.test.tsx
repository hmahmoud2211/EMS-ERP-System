import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { answerInventory, asked, button, choose, mark, press, sent, type } from './inventoryApp';
import { added, BARCODE, ok, product, READER } from './inventoryFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers();
});
afterEach(async () => {
  await settleApp();
  jest.restoreAllMocks();
});

const ONE = '/products/p-1';
const ROW = /^Pressure transmitter, PRD-00001/;

describe('the products', () => {
  it('say what each is, and open its page', async () => {
    answerInventory({
      'get /products': page([
        product(),
        product({ id: 'p-2', number: 'PRD-00002', name_en: 'Old one', status: 'inactive' }),
      ]),
    });
    const router = await startApp('/inventory/products');
    expect(await button(/^Old one, .*Inactive$/)).toBeOnTheScreen();
    await press(ROW);
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/products/p-1'));
  });

  it('are filtered by kind, and by a category with those under it', async () => {
    answerInventory();
    await startApp('/inventory/products');
    await mark(/Spare parts$/);
    await waitFor(() => expect(asked('/products')).toMatchObject({ kind: 'spare_part' }));
    await choose(/^Category/, /^Sensors/);
    await waitFor(() =>
      expect(asked('/products')).toMatchObject({
        kind: 'spare_part',
        category_id: 'c-sensor,c-pressure',
      }),
    );
  });

  it('can be read without the grant to change them', async () => {
    answerInventory({ [`get ${ONE}`]: ok(product({ can_manage: false })) }, READER);
    const router = await startApp('/inventory/products');
    await button(ROW);
    expect(screen.queryByRole('button', { name: 'New product' })).toBeNull();
    await press(ROW);
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/products/p-1'));
    expect(await screen.findByText('Specifications')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Edit' })).toBeNull();
  });

  it('are closed to whoever may not see them', async () => {
    answerInventory({}, {});
    await startApp('/inventory/products');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', '/products')).toHaveLength(0);
  });
});

describe('a product', () => {
  it('shows its values in words and with their units', async () => {
    answerInventory();
    await startApp('/inventory/products/p-1');
    expect(await screen.findByText('Range')).toBeOnTheScreen();
    expect(screen.getByText(/16 bar/)).toBeOnTheScreen();
    expect(screen.getByText('No')).toBeOnTheScreen();
    expect(screen.getByText('By serial number')).toBeOnTheScreen();
  });

  it('goes out of use', async () => {
    confirmWith('Deactivate');
    answerInventory({ [`post ${ONE}/actions/deactivate`]: ok(product({ status: 'inactive' })) });
    await startApp('/inventory/products/p-1');
    await press('Deactivate');
    await waitFor(() => expect(requestsTo('post', `${ONE}/actions/deactivate`)).toHaveLength(1));
    expect(sent('post', `${ONE}/actions/deactivate`)).toEqual({ version: 4 });
  });

  it('says why one with a history cannot be deleted', async () => {
    confirmWith('Delete');
    const refusal = { status: 409, data: envelope('record_in_use', 'Something refers to it.') };
    answerInventory({ [`delete ${ONE}`]: refusal });
    const router = await startApp('/inventory/products/p-1');
    await press('Delete');
    expect(await screen.findByText('Something refers to it.')).toBeOnTheScreen();
    expect(router.getPathname()).toBe('/inventory/products/p-1');
  });
});

describe('the form', () => {
  it('needs a name, a category, and a unit', async () => {
    answerInventory();
    await startApp('/inventory/products/new');
    await press('Save');
    expect(await screen.findByText('Give a name in English, Arabic, or both.')).toBeOnTheScreen();
    expect(screen.getAllByText('Choose one of the options.')).toHaveLength(2);
    expect(requestsTo('post', '/products')).toHaveLength(0);
  });

  it('adds one with its specifications, each with the value of its kind', async () => {
    answerInventory({ 'post /products': added(product()) });
    const router = await startApp('/inventory/products/new');
    await type(/^Name in English/, 'Level switch');
    await choose(/^Category/, /^Sensors/);
    await choose(/^Unit/, /^Piece/);
    await mark(/^By lot/);
    await press('Add a specification');
    await type(/^Label in English/, 'Lowest temperature');
    await type(/^Value/, 'typed before the kind');
    await mark('A number');
    await type(/^Value/, '-٢٠');
    await type(/^Measured in/, '°C');
    await press('Done');
    expect(await button(/^Lowest temperature, .*20 °C/)).toBeOnTheScreen();
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/products/p-1'));
    expect(sent('post', '/products')).toMatchObject({
      kind: 'equipment',
      name_en: 'Level switch',
      name_ar: null,
      category_id: 'c-sensor',
      unit_id: 'u-piece',
      tracking: 'lot',
      barcode: null,
      specifications: [
        { label_en: 'Lowest temperature', label_ar: null, number_value: '-20', number_unit: '°C' },
      ],
    });
    expect(sent('post', '/products').specifications).not.toEqual([
      expect.objectContaining({ text_value: expect.anything() as unknown }),
    ]);
  });

  it('tracks no service', async () => {
    answerInventory({ [`patch ${ONE}`]: ok(product()) });
    await startApp('/inventory/products/p-1/edit');
    await mark('Service');
    await waitFor(() => expect(screen.queryByRole('radio', { name: /^By lot/ })).toBeNull());
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', ONE)).toHaveLength(1));
    expect(sent('patch', ONE)).toMatchObject({ kind: 'service', tracking: 'none', version: 4 });
  });

  it('keeps every specification of an edited product as it was', async () => {
    answerInventory({ [`patch ${ONE}`]: ok(product()) });
    await startApp('/inventory/products/p-1/edit');
    await type(/^Brand/, 'Synthetic');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', ONE)).toHaveLength(1));
    expect(sent('patch', ONE)).toMatchObject({
      brand: 'Synthetic',
      barcode: BARCODE,
      specifications: [
        { label_en: 'Range', label_ar: null, number_value: '16', number_unit: 'bar' },
        { label_en: 'Explosion-proof', label_ar: null, yes_no_value: false },
      ],
    });
  });

  it('marks a specification that is not complete', async () => {
    answerInventory();
    await startApp('/inventory/products/p-1/edit');
    await press('Add a specification');
    await press('Done');
    await press('Save');
    expect(await button('Without a label, Incomplete')).toBeOnTheScreen();
    expect(requestsTo('patch', ONE)).toHaveLength(0);
  });

  it('says that another product has the barcode', async () => {
    const detail = { field: 'barcode', code: 'taken', message: 'Another product has it.' };
    const taken = { status: 409, data: envelope('duplicate_record', 'Used.', [detail]) };
    answerInventory({ [`patch ${ONE}`]: taken });
    await startApp('/inventory/products/p-1/edit');
    await type(/^Barcode/, '123');
    await press('Save');
    expect(await screen.findByText('Another product has it.')).toBeOnTheScreen();
  });
});
