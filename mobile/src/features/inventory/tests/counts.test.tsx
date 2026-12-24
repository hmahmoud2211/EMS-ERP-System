import { onlineManager } from '@tanstack/react-query';
import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { scan } from '@tests/utils/fakeCamera';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockHandler } from '@tests/utils/mockTransport';
import { act, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import type { CountedLine, CountLine } from '../api/stockControlApi';
import { button, choose, mark, press, sent, type } from './inventoryApp';
import { added, ok, READER } from './inventoryFixtures';
import { answerStock } from './stockApp';
import {
  adjustment,
  CABLE,
  CABLE_LINE,
  count,
  countLine,
  D1,
  TRANSMITTER_LINE,
} from './stockFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const NOW = new Date('2026-12-24T09:00:00Z');
beforeEach(async () => {
  await resetApp();
  onlineManager.setOnline(true);
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers({ now: NOW });
});
afterEach(async () => {
  onlineManager.setOnline(true);
  await settleApp();
  jest.restoreAllMocks();
});

const HERE = '/inventory/counts/c-1';
const LINES = '/inventory-counts/c-1/lines';
const connect = (online: boolean) => act(async () => onlineManager.setOnline(online));

/** A count that remembers what it is told, as the API does. */
function countServer(lines: CountLine[] = [CABLE_LINE, TRANSMITTER_LINE]) {
  let now = lines;
  const put: MockHandler = ({ data }) => {
    const told = (JSON.parse(String(data)) as { lines: CountedLine[] }).lines;
    now = now.map((line) => {
      const seen = told.find(
        (each) => each.product_id === line.product.id && each.serial_number === line.serial_number,
      );
      return seen
        ? {
            ...line,
            counted_quantity: String(seen.counted_quantity),
            counted_at: seen.counted_at ?? NOW.toISOString(),
          }
        : line;
    });
    return ok({ lines: [] });
  };
  return { [`get ${LINES}`]: () => page(now), [`put ${LINES}`]: put };
}

describe('a new count', () => {
  it('is of a warehouse, or of some of its bins', async () => {
    answerStock({ 'post /inventory-counts': added(count()) });
    const router = await startApp('/inventory/counts');
    await press('New count');
    await choose(/^Warehouse, required/, /^Main Store/);
    await press(/^Bins/);
    await press(/^Bin A1/);
    await press('Done');
    await press('Begin');
    await waitFor(() => expect(router.getPathname()).toBe(HERE));
    expect(sent('post', '/inventory-counts')).toEqual({
      warehouse_id: 'w-1',
      location_ids: ['l-a1'],
      note: null,
    });
  });
});

describe('counting', () => {
  it('says how far it is, and when each place was seen', async () => {
    answerStock(countServer());
    await startApp(HERE);
    expect(await screen.findByText('0 of 2')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Complete the count' })).toBeNull();
    await press(/^Signal cable.*To count$/);
    await type(/^Quantity/, '1.555');
    await press('Save');
    expect(await screen.findByText(/at most this many decimals: 2/)).toBeOnTheScreen();
    await type(/^Quantity/, '118.5');
    await press('Save');
    expect(await button(/^Signal cable.*Counted: 118\.5 M, Counted$/)).toBeOnTheScreen();
    expect(screen.getByText('1 of 2')).toBeOnTheScreen();
    const [line] = sent('put', LINES).lines as CountedLine[];
    expect(line).toMatchObject({
      product_id: 'p-cable',
      location_id: 'l-a1',
      lot_number: null,
      serial_number: null,
      counted_quantity: '118.5',
    });
    expect(Date.parse(line?.counted_at ?? '')).toBeGreaterThanOrEqual(NOW.getTime());
    // All of a long count isn't asked for again after each line.
    expect(requestsTo('get', LINES)).toHaveLength(1);
  });

  it('asks of an item only whether it is there', async () => {
    answerStock(countServer());
    await startApp(HERE);
    await press(/^Pressure transmitter/);
    await mark('No, it is missing');
    await press('Save');
    await waitFor(() => expect(requestsTo('put', LINES)).toHaveLength(1));
    expect(sent('put', LINES)).toMatchObject({
      lines: [{ serial_number: 'SYN-0001', counted_quantity: '0' }],
    });
  });

  it('finds a line by scanning it, and says which bins one is in', async () => {
    const elsewhere = countLine('cl-3', CABLE, { location: D1 });
    answerStock(countServer([CABLE_LINE, TRANSMITTER_LINE, elsewhere]));
    await startApp(HERE);
    await button(/^Signal cable.*A1/);
    await press('Scan what to count');
    await scan('SYN-0001');
    expect(await screen.findByRole('radio', { name: 'Yes, it is there' })).toBeOnTheScreen();
    await press('Close');
    await press('Scan what to count');
    await scan('CABLE-1');
    await act(async () => jest.advanceTimersByTime(1000));
    await waitFor(() =>
      expect(screen.queryByRole('button', { name: /^Pressure transmitter/ })).toBeNull(),
    );
    expect(await button(/^Signal cable.*D1/)).toBeOnTheScreen();
    await press('Scan what to count');
    await scan('NOWHERE');
    expect(await screen.findByText(/^Nothing on this count has .*NOWHERE/)).toBeOnTheScreen();
  });

  it('adds what was found where the count has nothing', async () => {
    answerStock(countServer());
    const router = await startApp(HERE);
    await press('Add something found');
    await choose(/^Product, required/, /^Grease/);
    await type('Lot number, required', 'L-7');
    await choose(/^Bin, required/, /^Bin A1/);
    await type(/^Quantity/, '3');
    expect(screen.queryByLabelText('Cost of one')).toBeNull();
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe(HERE));
    expect(sent('put', LINES)).toEqual({
      lines: [
        {
          product_id: 'p-grease',
          location_id: 'l-a1',
          lot_number: 'L-7',
          serial_number: null,
          counted_quantity: '3',
        },
      ],
    });
  });

  it('is only read by who may not count', async () => {
    answerStock(countServer(), READER);
    await startApp(HERE);
    expect(await screen.findByLabelText(/^Signal cable.*To count$/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Signal cable/ })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Scan what to count' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Cancel the count' })).toBeNull();
  });
});

describe('counting without a network', () => {
  it('keeps each place, the last of the same one, and sends them all later', async () => {
    answerStock(countServer());
    await startApp(HERE);
    await button(/^Signal cable/);
    await connect(false);
    await press(/^Signal cable/);
    await type(/^Quantity/, '100');
    await press('Save');
    expect(await button(/^Signal cable.*Counted: 100 M, Not sent yet$/)).toBeOnTheScreen();
    await press(/^Pressure transmitter/);
    await mark('Yes, it is there');
    await press('Save');
    await screen.findByText('2 of 2');
    await press(/^Signal cable/);
    await type(/^Quantity/, '101');
    await press('Save');
    await button(/^Signal cable.*Counted: 101 M, Not sent yet$/);
    expect(await screen.findByText("Some of it isn't sent yet")).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Complete the count' })).toBeNull();
    expect(requestsTo('put', LINES)).toHaveLength(0);

    await connect(true);
    await waitFor(() => expect(requestsTo('put', LINES)).toHaveLength(2));
    const told = requestsTo('put', LINES).map(
      ({ data }) => (JSON.parse(String(data)) as { lines: CountedLine[] }).lines[0],
    );
    expect(told.map((line) => line?.counted_quantity)).toEqual(['1', '101']);
    expect(await button('Complete the count')).toBeOnTheScreen();
    expect(await button(/^Signal cable.*Counted: 101 M, Counted$/)).toBeOnTheScreen();
    // Once for the screen, and once after everything arrived.
    expect(requestsTo('get', LINES)).toHaveLength(2);
  });

  it('says which place was not accepted', async () => {
    answerStock({
      ...countServer(),
      [`put ${LINES}`]: { status: 409, data: envelope('invalid_state_transition', 'Closed.') },
    });
    await startApp(HERE);
    await button(/^Signal cable/);
    await connect(false);
    await press(/^Signal cable/);
    await type(/^Quantity/, '100');
    await press('Save');
    await button(/Not sent yet$/);
    await connect(true);
    expect(await button(/^Signal cable.*Not accepted$/)).toBeOnTheScreen();
  });

  it('says so when the clock of the device is wrong', async () => {
    const details = [{ field: 'lines.0.counted_at', code: 'out_of_range', message: 'Range.' }];
    answerStock({
      ...countServer(),
      [`put ${LINES}`]: { status: 422, data: envelope('validation_error', 'Check it.', details) },
    });
    await startApp(HERE);
    await press(/^Signal cable/);
    await type(/^Quantity/, '100');
    await press('Save');
    expect(await screen.findByText(/This device's clock seems to be wrong/)).toBeOnTheScreen();
  });
});

describe('ending a count', () => {
  const COUNTED = [
    { ...CABLE_LINE, counted_quantity: '118.5', counted_at: NOW.toISOString() },
    { ...TRANSMITTER_LINE, counted_quantity: '1', counted_at: NOW.toISOString() },
  ];

  it('leads to the adjustment of what differs', async () => {
    const DONE = '/inventory-counts/c-1/actions/complete';
    let ended = false;
    const { id, number, status } = adjustment();
    const over = count({ status: 'completed', version: 2, adjustment: { id, number, status } });
    answerStock({
      'get /inventory-counts/c-1': () => ok(ended ? over : count()),
      [`get ${LINES}`]: () =>
        page(
          ended
            ? COUNTED.map((line, at) => ({ ...line, expected_quantity: at === 0 ? '120.5' : '1' }))
            : COUNTED,
        ),
      [`post ${DONE}`]: () => {
        ended = true;
        return ok(over);
      },
    });
    confirmWith('Complete the count');
    const router = await startApp(HERE);
    await press('Complete the count');
    await waitFor(() => expect(sent('post', DONE)).toEqual({ version: 1 }));
    await mark(/Different$/);
    expect(
      await screen.findByLabelText(/^Signal cable.*Ledger: 120\.5 M, Different$/),
    ).toBeOnTheScreen();
    expect(screen.queryByLabelText(/^Pressure transmitter/)).toBeNull();
    await press('The adjustment of its differences');
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/adjustments/a-1'));
  });

  it('or changes nothing at all', async () => {
    const CANCEL = '/inventory-counts/c-1/actions/cancel';
    answerStock({ [`post ${CANCEL}`]: ok(count({ status: 'cancelled' })) });
    confirmWith('Cancel the count');
    await startApp(HERE);
    await press('Cancel the count');
    await waitFor(() => expect(sent('post', CANCEL)).toEqual({ version: 1 }));
  });
});
