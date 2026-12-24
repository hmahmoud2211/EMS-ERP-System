import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { requestsTo } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { asked, choose, mark, press, sent, type } from './inventoryApp';
import { added, ok, READER } from './inventoryFixtures';
import { answerStock } from './stockApp';
import { reservation } from './stockFixtures';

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

describe('the reservations', () => {
  it('begin with those that still keep something', async () => {
    answerStock();
    const router = await startApp('/inventory/reservations');
    await screen.findByText('Pump station, Sunday');
    expect(asked('/stock-reservations')).toMatchObject({ status: 'active' });
    await mark(/Issued$/);
    await waitFor(() => expect(asked('/stock-reservations')).toMatchObject({ status: 'consumed' }));
    await press(/^Signal cable/);
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/reservations/r-1'));
    expect(await screen.findByText('20.5 M')).toBeOnTheScreen();
  });

  it('say what they are for, and keep one thing', async () => {
    answerStock({ 'post /stock-reservations': added(reservation()) });
    const router = await startApp('/inventory/reservations/new');
    await choose(/^Warehouse, required/, /^Main Store/);
    await choose(/^What to take, required/, /^Pressure transmitter.*SYN-0001/);
    await press('Reserve');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await type(/^What it is for/, 'Synthetic job');
    await press('Reserve');
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/reservations/r-1'));
    expect(sent('post', '/stock-reservations')).toEqual({
      product_id: 'p-1',
      location_id: 'l-a1',
      lot_number: null,
      serial_number: 'SYN-0001',
      quantity: '1',
      note: 'Synthetic job',
    });
  });

  it('show what the API refuses on the field it is about', async () => {
    const details = [{ field: 'quantity', code: 'out_of_range', message: 'Only 3 are free.' }];
    answerStock({
      'post /stock-reservations': {
        status: 409,
        data: envelope('insufficient_stock', 'Not enough.', details),
      },
    });
    await startApp('/inventory/reservations/new');
    await type(/^What it is for/, 'Synthetic job');
    await choose(/^Warehouse, required/, /^Main Store/);
    await choose(/^What to take, required/, /^Signal cable/);
    await type(/^Quantity/, '4');
    await press('Reserve');
    expect(await screen.findByText('Only 3 are free.')).toBeOnTheScreen();
  });

  it('are released once that is confirmed', async () => {
    const RELEASE = '/stock-reservations/r-1/actions/release';
    answerStock({ [`post ${RELEASE}`]: ok(reservation({ status: 'released' })) });
    confirmWith('Release it');
    await startApp('/inventory/reservations/r-1');
    await press('Release it');
    await waitFor(() => expect(sent('post', RELEASE)).toEqual({ version: 3 }));
    expect(await screen.findByText('Reservation released')).toBeOnTheScreen();
  });

  it('offer nothing more once released, or to who only reads', async () => {
    answerStock({}, READER);
    await startApp('/inventory/reservations/r-1');
    await screen.findByText('Signal cable');
    expect(screen.queryByRole('button', { name: 'Issue it' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Release it' })).toBeNull();
    expect(requestsTo('post', '/stock-reservations')).toHaveLength(0);
  });
});
