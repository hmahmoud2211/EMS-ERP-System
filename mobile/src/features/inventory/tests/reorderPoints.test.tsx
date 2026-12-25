import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { asked, choose, mark, press, sent, type } from './inventoryApp';
import { added, ok, READER } from './inventoryFixtures';
import { answerStock } from './stockApp';
import { CABLE, reorderRule } from './stockFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});
afterEach(async () => {
  await settleApp();
  jest.restoreAllMocks();
});

const RULES = '/reorder-rules';
const ONE = `${RULES}/rr-1`;
const DUE = `${RULES}/due`;
const LIST = '/inventory/reorder-points';

describe('the reorder points', () => {
  it('say what is free, when to order, and what has run low', async () => {
    const plenty = reorderRule({ id: 'rr-3', available_quantity: '90', is_due: false });
    const low = reorderRule({ id: 'rr-2', available_quantity: '5', below_minimum: true });
    answerStock({
      [`get ${RULES}`]: page([reorderRule(), low, plenty]),
      [`get ${DUE}`]: page([low]),
    });
    await startApp('/inventory');
    await press('Reorder points');
    expect(await screen.findByText('Main Store · Free to use: 40 M')).toBeOnTheScreen();
    expect(screen.getAllByText('Order 200 M')).toHaveLength(2);
    expect(screen.getByText('Order again at 50 M · Order 200 M')).toBeOnTheScreen();
    expect(screen.getByLabelText('Status: To order again')).toBeOnTheScreen();
    expect(screen.getByLabelText('Status: Below the minimum')).toBeOnTheScreen();
    expect(requestsTo('get', DUE)).toHaveLength(0);
    await mark(/To order again$/);
    await waitFor(() => expect(screen.queryByText(/Free to use: 40 M/)).toBeNull());
    await choose(/^Warehouse/, /^Main Store/);
    await waitFor(() => expect(asked(DUE)).toMatchObject({ warehouse_id: 'w-1' }));
  });

  it('are added for a product in a warehouse, the point no less than the minimum', async () => {
    answerStock({ [`post ${RULES}`]: added(reorderRule()) });
    await startApp(`${LIST}/new`);
    await choose(/^Product, required/, /^Signal cable/);
    await choose(/^Warehouse, required/, /^Main Store/);
    expect(await screen.findByText(/In the product's unit: M\./)).toBeOnTheScreen();
    await type(/^Minimum/, '20');
    await type(/^Order again at/, '10');
    await type(/^How much to order/, '0');
    await press('Save');
    expect(await screen.findByText("This can't be less than the minimum.")).toBeOnTheScreen();
    expect(screen.getByText(/^Enter a number above zero/)).toBeOnTheScreen();
    await type(/^Order again at/, '50');
    await type(/^How much to order/, '');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', RULES)).toHaveLength(1));
    expect(sent('post', RULES)).toEqual({
      product_id: CABLE.id,
      warehouse_id: 'w-1',
      minimum_quantity: '20',
      reorder_point: '50',
      reorder_quantity: null,
    });
  });

  it('show what the API refuses on the field it is about', async () => {
    const details = [{ field: 'product_id', code: 'duplicate', message: 'It has one already.' }];
    const refused = envelope('duplicate_record', 'It exists.', details);
    answerStock({ [`post ${RULES}`]: { status: 409, data: refused } });
    await startApp(`${LIST}/new`);
    await choose(/^Product, required/, /^Signal cable/);
    await choose(/^Warehouse, required/, /^Main Store/);
    await type(/^Minimum/, '0');
    await type(/^Order again at/, '0');
    await press('Save');
    expect(await screen.findByText('It has one already.')).toBeOnTheScreen();
  });

  it('keep their product and warehouse, and are deleted once confirmed', async () => {
    answerStock({ [`patch ${ONE}`]: ok(reorderRule({ version: 4 })), [`delete ${ONE}`]: ok(null) });
    const router = await startApp(LIST);
    await press(/^Signal cable/);
    await waitFor(() => expect(router.getPathname()).toBe(`${LIST}/rr-1`));
    expect(await screen.findByLabelText(/^Order again at/)).toHaveDisplayValue('50');
    await type(/^Order again at/, '60');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe(LIST));
    expect(sent('patch', ONE)).toEqual({
      version: 3,
      minimum_quantity: '20',
      reorder_point: '60',
      reorder_quantity: '200',
    });
    await press(/^Signal cable/);
    confirmWith('Delete');
    await press('Delete');
    await waitFor(() => expect(requestsTo('delete', ONE)).toHaveLength(1));
  });

  it('are only read by whoever keeps no warehouse', async () => {
    answerStock({}, READER);
    await startApp(LIST);
    await screen.findByText('Signal cable');
    expect(screen.queryByRole('button', { name: 'New reorder point' })).toBeNull();
    expect(screen.queryByRole('button', { name: /^Signal cable/ })).toBeNull();
  });
});
