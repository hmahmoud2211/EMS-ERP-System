import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { requestsTo } from '@tests/utils/mockApi';
import { screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { button, choose, press, sent, type } from './inventoryApp';
import { added, ok } from './inventoryFixtures';
import { answerStock } from './stockApp';
import { adjustment, AT, KEEPER, ME, STOCK_MANAGER } from './stockFixtures';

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

const NEW = '/inventory/adjustments/new';
const ACT = '/stock-adjustments/a-1/actions';

describe('asking for an adjustment', () => {
  it('takes out what is damaged, with a minus', async () => {
    answerStock({ 'post /stock-adjustments': added(adjustment()) });
    const router = await startApp('/inventory/adjustments');
    await press('Ask for an adjustment');
    await choose(/^What happened, required/, 'It is damaged and written off');
    await choose(/^Warehouse, required/, /^Main Store/);
    await choose(/^What to take, required/, /^Signal cable/);
    await type(/^Quantity/, '4');
    await press('Ask for approval');
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/adjustments/a-1'));
    expect(sent('post', '/stock-adjustments')).toEqual({
      warehouse_id: 'w-1',
      reason: 'damage',
      note: null,
      lines: [
        {
          product_id: 'p-cable',
          location_id: 'l-a1',
          lot_number: null,
          serial_number: null,
          quantity: '-4',
          unit_cost: null,
        },
      ],
    });
  });

  it('brings in what there is more of, one item on a line', async () => {
    answerStock({ 'post /stock-adjustments': added(adjustment()) });
    await startApp(NEW);
    await choose(/^What happened, required/, 'It is lost');
    await choose(/^Warehouse, required/, /^Main Store/);
    await button(/^What to take, required/);
    await choose(/^What happened, required/, 'Correction: there is more than recorded');
    expect(screen.queryByRole('button', { name: /^What to take/ })).toBeNull();
    await choose(/^Product, required/, /^Pressure transmitter/);
    await type('Serial number, required', 'SYN-9');
    await choose(/^Bin, required/, /^Bin A1/);
    await press('Ask for approval');
    await waitFor(() => expect(requestsTo('post', '/stock-adjustments')).toHaveLength(1));
    expect(sent('post', '/stock-adjustments')).toMatchObject({
      reason: 'correction',
      lines: [{ product_id: 'p-1', serial_number: 'SYN-9', quantity: '1' }],
    });
  });
});

describe('deciding on an adjustment', () => {
  it('is for somebody else, who sees how much more or less', async () => {
    answerStock({ [`post ${ACT}/approve`]: ok(adjustment({ status: 'approved', version: 3 })) });
    confirmWith('Approve');
    await startApp('/inventory/adjustments/a-1');
    expect(await screen.findByText('-4 M')).toBeOnTheScreen();
    await press('Approve');
    await waitFor(() => expect(sent('post', `${ACT}/approve`)).toEqual({ version: 2 }));
    expect(await screen.findByText('Adjustment approved')).toBeOnTheScreen();
  });

  it('gives a reason for no', async () => {
    answerStock({ [`post ${ACT}/reject`]: ok(adjustment({ status: 'rejected', version: 3 })) });
    await startApp('/inventory/adjustments/a-1');
    await press('Reject');
    await type('Reason, required', 'Count it again');
    await press('Reject', 1);
    await waitFor(() =>
      expect(sent('post', `${ACT}/reject`)).toEqual({ version: 2, note: 'Count it again' }),
    );
  });

  it('is not for whoever asked: they wait, or withdraw it', async () => {
    const own = adjustment({ requested_by: ME });
    answerStock({
      'get /stock-adjustments/a-1': ok(own),
      [`post ${ACT}/cancel`]: ok(adjustment({ requested_by: ME, status: 'cancelled' })),
    });
    confirmWith('Withdraw it');
    await startApp('/inventory/adjustments/a-1');
    expect(await screen.findByText('Waiting for somebody else')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Approve' })).toBeNull();
    await press('Withdraw it');
    await waitFor(() => expect(sent('post', `${ACT}/cancel`)).toEqual({ version: 2 }));
  });

  it('is not for whoever lacks the grant', async () => {
    const { 'inventory.adjustments.approve': _, ...keeper } = STOCK_MANAGER;
    answerStock({}, keeper);
    await startApp('/inventory/adjustments/a-1');
    await screen.findByText('Crushed in the rack');
    expect(screen.queryByRole('button', { name: 'Approve' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Reject' })).toBeNull();
  });

  it('leads to what it moved, and to the count it came from', async () => {
    answerStock({
      'get /stock-adjustments/a-1': ok(
        adjustment({
          status: 'approved',
          reason: 'count',
          count_id: 'c-1',
          operation_id: 'op-1',
          decided_by: KEEPER,
          decided_at: AT,
        }),
      ),
    });
    const router = await startApp('/inventory/adjustments/a-1');
    await button('Stock count');
    await press('What it moved');
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/operations/op-1'));
  });
});
