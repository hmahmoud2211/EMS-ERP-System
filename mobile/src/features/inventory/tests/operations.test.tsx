import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { scan } from '@tests/utils/fakeCamera';
import { requestsTo } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { asked, button, choose, press, sent, type } from './inventoryApp';
import { added, BARCODE, ok, READER } from './inventoryFixtures';
import { answerStock } from './stockApp';
import { CABLE, issue, STOCK_MANAGER, TRANSMITTER } from './stockFixtures';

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

const NEW = '/inventory/operations/new';
const problem = (field: string, message: string, code = 'validation_error', status = 422) => ({
  status,
  data: envelope(code, 'Check the fields.', [{ field, code: 'invalid', message }]),
});

describe('an operation', () => {
  it('begins with what it does', async () => {
    answerStock();
    const router = await startApp('/inventory/operations');
    await press('New operation');
    await press('Transfer stock');
    await waitFor(() => expect(router.getPathname()).toBe(NEW));
    expect(await button(/^From warehouse, required/)).toBeOnTheScreen();
  });

  it('shows what it moved, and what that cost', async () => {
    answerStock();
    await startApp('/inventory/operations/op-1');
    expect(await button(/12\.50 each, EGP.375\.00 in all/)).toBeOnTheScreen();
    expect(screen.getByText('For the synthetic job')).toBeOnTheScreen();
  });

  it('is closed to who only reads, and offers them nothing', async () => {
    answerStock({}, READER);
    await startApp(`${NEW}?kind=receipt`);
    expect(await screen.findByText('No access')).toBeOnTheScreen();
  });
});

describe('receiving', () => {
  it('takes a scanned product with its serial numbers, and what one cost', async () => {
    answerStock({
      'get /products/by-barcode': ok(TRANSMITTER),
      'post /stock-receipts': added(issue({ kind: 'receipt' })),
    });
    const router = await startApp(`${NEW}?kind=receipt`);
    await choose(/^Warehouse, required/, /^Main Store/);
    await press('Scan a product');
    await scan(BARCODE);
    await button(/^Product, required: Pressure transmitter/);
    await type('Serial numbers, required', 'SYN-1\nSYN-2');
    await press('Scan a serial number');
    await scan('SYN-3');
    await choose(/^Bin, required/, /^Bin A1/);
    await type('Cost of one', '125.5');
    await press('Receive');
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/operations/op-1'));
    expect(sent('post', '/stock-receipts')).toEqual({
      warehouse_id: 'w-1',
      note: null,
      lines: [
        {
          product_id: 'p-1',
          quantity: '3',
          lot_number: null,
          serial_numbers: ['SYN-1', 'SYN-2', 'SYN-3'],
          location_id: 'l-a1',
          expires_on: null,
          unit_cost: '125.5',
        },
      ],
    });
    expect(requestsTo('post', '/stock-receipts')[0]?.headers['Idempotency-Key']).toBeTruthy();
  });

  it('asks for the lot of what has one, and for a quantity as fine as its unit', async () => {
    answerStock({ 'post /stock-receipts': added(issue()) });
    await startApp(`${NEW}?kind=receipt`);
    await choose(/^Warehouse, required/, /^Main Store/);
    await choose(/^Product, required/, /^Grease/);
    await type(/^Quantity/, '1.5');
    await press('Receive');
    expect(await screen.findByText('Enter a whole number above zero.')).toBeOnTheScreen();
    expect(screen.getByText('Fill in this field.')).toBeOnTheScreen();
    expect(requestsTo('post', '/stock-receipts')).toHaveLength(0);
  });

  it('says that a first receipt needs a cost also where there is no field for it', async () => {
    const { 'inventory.valuation.view': _, ...keeper } = STOCK_MANAGER;
    answerStock(
      { 'post /stock-receipts': problem('lines.0.unit_cost', 'It has no cost yet.') },
      keeper,
    );
    await startApp(`${NEW}?kind=receipt`);
    await choose(/^Warehouse, required/, /^Main Store/);
    await choose(/^Product, required/, /^Signal cable/);
    expect(screen.queryByLabelText('Cost of one')).toBeNull();
    await type(/^Quantity/, '10');
    await choose(/^Bin, required/, /^Bin A1/);
    await press('Receive');
    expect(await screen.findByText('It has no cost yet.')).toBeOnTheScreen();
  });
});

describe('issuing', () => {
  it('takes what is in stock, and no more than is free', async () => {
    answerStock({ 'post /stock-issues': added(issue()) });
    await startApp(`${NEW}?kind=issue`);
    await choose(/^Warehouse, required/, /^Main Store/);
    await choose(/^What to take, required/, /^Signal cable.*100 M/);
    expect(asked('/stock')).toMatchObject({ warehouse_id: 'w-1' });
    await type(/^Quantity/, '100.25');
    await press('Issue');
    expect(await screen.findByText('Only 100 can be taken.')).toBeOnTheScreen();
    await type(/^Quantity/, '30');
    await press('Done');
    await press('Add a line');
    await choose(/^What to take, required/, /^Pressure transmitter.*SYN-0001/);
    expect(screen.queryByLabelText(/^Quantity/)).toBeNull();
    await press('Issue');
    await waitFor(() => expect(requestsTo('post', '/stock-issues')).toHaveLength(1));
    expect(sent('post', '/stock-issues').lines).toEqual([
      {
        product_id: 'p-cable',
        quantity: '30',
        lot_number: null,
        serial_numbers: [],
        location_id: 'l-a1',
        reservation_id: null,
      },
      {
        product_id: 'p-1',
        quantity: '1',
        lot_number: null,
        serial_numbers: ['SYN-0001'],
        location_id: 'l-a1',
        reservation_id: null,
      },
    ]);
  });

  it('shows only what there is of a scanned product', async () => {
    answerStock({ 'get /products/by-barcode': ok(CABLE) });
    await startApp(`${NEW}?kind=issue`);
    await choose(/^Warehouse, required/, /^Main Store/);
    await press('Scan a product');
    await scan('CABLE-1');
    expect(await screen.findByText('Only what there is of Signal cable.')).toBeOnTheScreen();
    await press(/^What to take/);
    await waitFor(() => expect(asked('/stock')).toMatchObject({ product_id: 'p-cable' }));
  });

  it('marks the line that the API refuses, also when it is closed', async () => {
    answerStock({
      'post /stock-issues': problem(
        'lines.0.location_id',
        "What is in this bin is damaged. It can't be issued or reserved.",
      ),
    });
    await startApp(`${NEW}?kind=issue`);
    await choose(/^Warehouse, required/, /^Main Store/);
    await choose(/^What to take, required/, /^Pressure transmitter/);
    await press('Done');
    await press('Issue');
    await press(/^Pressure transmitter.*Incomplete$/);
    expect(await screen.findByText(/^What is in this bin is damaged/)).toBeOnTheScreen();
  });

  it('is of what was reserved, as much as is left of it', async () => {
    answerStock({ 'post /stock-issues': added(issue()) });
    await startApp('/inventory/reservations/r-1');
    await press('Issue it');
    await press(/^Signal cable, 15\.5 M/);
    expect(await screen.findByLabelText(/^Quantity/)).toHaveDisplayValue('15.5');
    await press('Issue');
    await waitFor(() => expect(requestsTo('post', '/stock-issues')).toHaveLength(1));
    expect(sent('post', '/stock-issues')).toMatchObject({
      warehouse_id: 'w-1',
      note: 'Pump station, Sunday',
      lines: [{ product_id: 'p-cable', quantity: '15.5', reservation_id: 'r-1' }],
    });
  });
});

describe('transferring', () => {
  it('names both bins, and starts again from another warehouse', async () => {
    answerStock({ 'post /stock-transfers': added(issue({ kind: 'transfer' })) });
    await startApp(`${NEW}?kind=transfer`);
    await choose(/^From warehouse, required/, /^Main Store/);
    expect(screen.queryByText('Lines')).toBeNull();
    await choose(/^To warehouse, required/, /^Depot/);
    await choose(/^What to take, required/, /^Signal cable/);
    await type(/^Quantity/, '5');
    await press(/^To bin, required/);
    await waitFor(() => expect(asked('/storage-locations')).toMatchObject({ warehouse_id: 'w-2' }));
    await press(/^Bin A1/);
    await press('Transfer');
    await waitFor(() => expect(requestsTo('post', '/stock-transfers')).toHaveLength(1));
    expect(sent('post', '/stock-transfers')).toMatchObject({
      warehouse_id: 'w-1',
      to_warehouse_id: 'w-2',
      lines: [{ from_location_id: 'l-a1', to_location_id: 'l-a1', quantity: '5' }],
    });
  });

  it('forgets what was chosen in the other warehouse', async () => {
    answerStock();
    await startApp(`${NEW}?kind=issue`);
    await choose(/^Warehouse, required/, /^Main Store/);
    await choose(/^What to take, required/, /^Signal cable/);
    await choose(/^Warehouse, required/, /^Depot/);
    expect(await button('What to take, required: Not chosen')).toBeOnTheScreen();
  });
});

describe('taking back', () => {
  const TWO = issue({
    moves: [
      { ...issue().moves[0]!, id: 'm-0', returned_quantity: '30' },
      issue().moves[0]!,
      { ...issue().moves[0]!, id: 'm-2', returned_quantity: '0' },
    ],
  });

  it('sends only what comes back, and marks the right line', async () => {
    answerStock({
      'get /stock-operations/op-1': ok(TWO),
      'post /stock-returns': problem('lines.0.quantity', 'More than is still out.'),
    });
    await startApp('/inventory/operations/op-1');
    await press('Take back');
    const fields = await screen.findAllByLabelText('Signal cable');
    expect(fields).toHaveLength(2);
    expect(screen.getByText('Still out: 20 M')).toBeOnTheScreen();
    await press('Take back');
    expect(await screen.findByText('Enter how much of something comes back.')).toBeOnTheScreen();

    await press(/^All of it: Signal cable$/, 1);
    await choose(/^Bin, required/, /^Bin A1/);
    await press('Take back');
    expect(await screen.findByText('More than is still out.')).toBeOnTheScreen();
    expect(sent('post', '/stock-returns')).toEqual({
      warehouse_id: 'w-1',
      note: null,
      lines: [{ move_id: 'm-2', quantity: '30', location_id: 'l-a1' }],
    });
  });

  it('is not offered once everything is back, or for something else', async () => {
    answerStock({ 'get /stock-operations/op-1': ok(issue({ kind: 'receipt' })) });
    await startApp('/inventory/operations/op-1');
    await screen.findByText('Receipt');
    expect(screen.queryByRole('button', { name: 'Take back' })).toBeNull();
  });
});
