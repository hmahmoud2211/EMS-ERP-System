import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { asked, button, choose, mark, press, sent, type } from './inventoryApp';
import { added, ok, READER } from './inventoryFixtures';
import { answerStock } from './stockApp';
import {
  A1,
  bin,
  CABLE,
  D1,
  held,
  move,
  productStock,
  serial,
  STORE,
  TRANSMITTER,
} from './stockFixtures';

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

describe('what is on hand', () => {
  it('says how much, where, and what is reserved, by warehouse and bin', async () => {
    answerStock();
    const router = await startApp('/inventory/stock');
    const row = await button(/^Signal cable/);
    expect(row).toHaveAccessibleName(/120\.5 M/);
    expect(row).toHaveAccessibleName(/Main Store · A1 · Reserved: 20\.5 M/);
    expect(await button(/^Pressure transmitter.*Serial SYN-0001/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Bin:/ })).toBeNull();

    await choose(/^Warehouse:/, /^Main Store/);
    await waitFor(() => expect(asked('/stock')).toMatchObject({ warehouse_id: 'w-1' }));
    await choose(/^Bin:/, /^Bin A1/);
    await waitFor(() =>
      expect(asked('/stock')).toMatchObject({ warehouse_id: 'w-1', location_id: 'l-a1' }),
    );
    expect(asked('/storage-locations')).toMatchObject({ warehouse_id: 'w-1', status: 'active' });

    await press(/^Signal cable/);
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/products/p-cable'));
  });

  it('marks what is damaged', async () => {
    const broken = { ...A1, id: 'l-dmg', code: 'DMG', holds_damaged: true };
    answerStock({ 'get /stock': page([held('q', CABLE, '2', { location: broken })]) });
    await startApp('/inventory/stock');
    expect(await button(/Main Store · DMG · Damaged stock/)).toBeOnTheScreen();
  });

  it('is on the product with its cost, for whoever may see that', async () => {
    answerStock({
      'get /products/p-cable': ok(CABLE),
      'get /products/p-cable/stock': ok(productStock),
    });
    const router = await startApp('/inventory/products/p-cable');
    expect(await screen.findByText('100 M')).toBeOnTheScreen();
    expect(screen.getByText(/^EGP.12\.50$/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Serial numbers' })).toBeNull();
    await press('Stock ledger');
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/moves'));
    await waitFor(() => expect(asked('/stock-moves')).toMatchObject({ product_id: 'p-cable' }));
    expect(await screen.findByText('Signal cable')).toBeOnTheScreen();
  });

  it('leaves the cost out where the API does', async () => {
    const { average_cost: _, ...without } = productStock;
    answerStock({ 'get /products/p-1/stock': ok(without) }, READER);
    await startApp('/inventory/products/p-1');
    expect(await screen.findByText('Free to use')).toBeOnTheScreen();
    expect(screen.queryByText('Average cost')).toBeNull();
    expect(await button('Serial numbers')).toBeOnTheScreen();
  });
});

describe('the ledger', () => {
  it('is filtered by kind and warehouse, and opens the operation', async () => {
    answerStock();
    const router = await startApp('/inventory/moves');
    await mark(/Issues$/);
    await waitFor(() => expect(asked('/stock-moves')).toMatchObject({ kind: 'issue' }));
    await choose(/^Warehouse:/, /^Depot/);
    await waitFor(() =>
      expect(asked('/stock-moves')).toMatchObject({ kind: 'issue', warehouse_id: 'w-2' }),
    );
    await press(/^Signal cable.*From Main Store · A1/);
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/operations/op-1'));
  });
});

describe('a serial number', () => {
  it('is found by its status, and shows everywhere it has been', async () => {
    const labelled = { product: TRANSMITTER, serial: { id: 'sn-1', number: 'SYN-0001' } };
    answerStock({
      'get /serial-numbers': page([serial({ status: 'issued', location: null })]),
      'get /serial-numbers/sn-1': ok(serial({ status: 'issued', location: null })),
      'get /stock-moves': page([
        move({ ...labelled, quantity: '1' }),
        move({
          ...labelled,
          id: 'm-0',
          kind: 'transfer',
          operation_id: 'op-0',
          operation_number: 'TRF-2026-00001',
          from_location: D1,
          to_location: A1,
        }),
      ]),
    });
    const router = await startApp('/inventory/serials');
    await mark(/Issued$/);
    await waitFor(() => expect(asked('/serial-numbers')).toMatchObject({ status: 'issued' }));
    await press(/^SYN-0001, Pressure transmitter, Issued$/);
    expect(await screen.findByText('Depot · D1 to Main Store · A1')).toBeOnTheScreen();
    expect(asked('/stock-moves')).toMatchObject({ serial_id: 'sn-1' });
    await press('TRF-2026-00001');
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/operations/op-0'));
  });
});

describe('the warehouses', () => {
  it('open with their bins, and only read for who may not manage them', async () => {
    answerStock({}, READER);
    const router = await startApp('/inventory/warehouses');
    expect(screen.queryByRole('button', { name: 'New warehouse' })).toBeNull();
    await press(/^Main Store/);
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/warehouses/w-1'));
    expect(await screen.findByText('A1')).toBeOnTheScreen();
    expect(screen.getByLabelText(/^DMG, .*Damaged stock$/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Edit' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'New bin' })).toBeNull();
  });

  it('are added to a branch, which stays', async () => {
    answerStock({ 'post /warehouses': added(STORE), 'patch /warehouses/w-1': ok(STORE) });
    await startApp('/inventory/warehouses/new');
    await type(/^Code/, 'WH3');
    await type('Name in English', 'Third store');
    await choose(/^Branch, required/, /^Head Office/);
    await press('Save');
    await waitFor(() => expect(requestsTo('post', '/warehouses')).toHaveLength(1));
    expect(sent('post', '/warehouses')).toEqual({
      code: 'WH3',
      name_en: 'Third store',
      name_ar: null,
      branch_id: 'b-1',
      address: null,
    });
  });

  it('are changed without their branch', async () => {
    answerStock({ 'patch /warehouses/w-1': ok({ ...STORE, version: 2 }) });
    await startApp('/inventory/warehouses/w-1/edit');
    expect(await button(/^Branch, required: Head Office/)).toBeDisabled();
    await type('Address', 'Synthetic street 1');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', '/warehouses/w-1')).toHaveLength(1));
    expect(sent('patch', '/warehouses/w-1')).toEqual({
      code: 'WH1',
      name_en: 'Main Store',
      name_ar: 'المستودع الرئيسي',
      address: 'Synthetic street 1',
      version: 1,
    });
  });

  it('get bins, some for what is damaged', async () => {
    answerStock({ 'post /storage-locations': added(bin(A1)) });
    await startApp('/inventory/warehouses/w-1');
    await press('New bin');
    await type(/^Code/, 'B1');
    await type('Name in English', 'Bin B1');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', '/storage-locations')).toHaveLength(1));
    expect(sent('post', '/storage-locations')).toEqual({
      code: 'B1',
      name_en: 'Bin B1',
      name_ar: null,
      holds_damaged: false,
      warehouse_id: 'w-1',
    });
  });
});
