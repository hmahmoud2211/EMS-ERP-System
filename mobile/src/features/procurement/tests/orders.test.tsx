import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { DELIVERY_ROUTES, order } from './deliveryFixtures';
import {
  answerProcurement,
  asked,
  choose,
  hidden,
  mark,
  press,
  sent,
  type,
} from './procurementApp';
import { added, AT, BUYER, MANAGER, NILE, ok } from './procurementFixtures';
import { rfq } from './purchasingFixtures';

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

const PAGE = '/procurement/orders/po-1';
const NEW = '/procurement/orders/new?purchaseRequestId=pq-1';

describe('making an order', () => {
  it('takes what an approved request needs, at the prices that were agreed', async () => {
    answerProcurement({
      ...DELIVERY_ROUTES,
      'post /purchase-orders': added(order({ status: 'draft' })),
    });
    const router = await startApp(NEW);
    expect(await screen.findByDisplayValue('Pump station sensors')).toBeOnTheScreen();
    await choose(/^Supplier, required/, /^Nile Cables/);
    await type('Price of one: Pressure sensor', '250');
    // The cable isn't ordered here.
    await type('Quantity to order: Shielded cable', '');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe(PAGE));
    expect(sent('post', '/purchase-orders')).toMatchObject({
      purchase_request_id: 'pq-1',
      supplier_id: 's-1',
      currency_code: 'EGP',
      title: 'Pump station sensors',
      delivery_cost: '0',
      lines: [{ request_line_id: 'pl-1', quantity: '4', unit_price: '250' }],
    });
  });

  it('asks for a price of what is ordered, and says how much isn’t ordered yet', async () => {
    const details = [
      {
        field: 'lines.0.quantity',
        code: 'out_of_range',
        message: 'No',
        params: { left: '1.5000' },
      },
    ];
    answerProcurement({
      ...DELIVERY_ROUTES,
      'post /purchase-orders': {
        status: 422,
        data: { error: { code: 'validation_error', message: 'Check the fields', details } },
      },
    });
    await startApp(NEW);
    await choose(/^Supplier, required/, /^Nile Cables/);
    await type('Quantity to order: Pressure sensor', '');
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    expect(requestsTo('post', '/purchase-orders')).toHaveLength(0);
    await type('Price of one: Shielded cable', '8');
    await press('Save');
    expect(await screen.findByText("Only 1.5 of it isn't ordered yet.")).toBeOnTheScreen();
  });

  it('starts from the quotation that was selected', async () => {
    const selection = {
      quotation_id: 'q-1',
      supplier: NILE,
      selected_by: BUYER,
      selected_at: AT,
    };
    answerProcurement({
      ...DELIVERY_ROUTES,
      'get /rfqs/rq-1': ok(rfq({ status: 'closed', selection })),
      'post /purchase-orders': added(order({ status: 'draft' })),
    });
    confirmWith('Make the order');
    const router = await startApp('/procurement/rfqs/rq-1');
    await press('Make the purchase order');
    await waitFor(() => expect(router.getPathname()).toBe(PAGE));
    expect(sent('post', '/purchase-orders')).toEqual({ rfq_id: 'rq-1' });
  });

  it('is for whoever makes orders and sees prices', async () => {
    const { 'procurement.prices.view': _, ...others } = MANAGER;
    answerProcurement(DELIVERY_ROUTES, others);
    await startApp(NEW);
    expect(await screen.findByText('No access')).toBeOnTheScreen();
  });
});

describe('an order', () => {
  it('goes for approval, and a first draft can still be deleted', async () => {
    const draft = order({ status: 'draft', approved_at: null, sent_at: null });
    answerProcurement({
      ...DELIVERY_ROUTES,
      'get /purchase-orders/po-1': ok(draft),
      'post /purchase-orders/po-1/actions/submit': ok(order({ status: 'in_review' })),
    });
    await startApp(PAGE);
    await press('Send for approval');
    await waitFor(() =>
      expect(sent('post', '/purchase-orders/po-1/actions/submit')).toEqual({
        version: 1,
        request_type_id: null,
      }),
    );
    expect(hidden('Mark as sent')).toBe(true);
  });

  it('is marked as sent once it is approved', async () => {
    answerProcurement({
      ...DELIVERY_ROUTES,
      'get /purchase-orders/po-1': ok(order({ status: 'approved', sent_at: null })),
      'post /purchase-orders/po-1/actions/send': ok(order()),
    });
    confirmWith('Mark as sent');
    await startApp(PAGE);
    await press('Mark as sent');
    await waitFor(() =>
      expect(sent('post', '/purchase-orders/po-1/actions/send')).toEqual({ version: 1 }),
    );
    expect(hidden('Receive goods')).toBe(true);
  });

  it('that is approved changes only in how it comes', async () => {
    answerProcurement({ ...DELIVERY_ROUTES, 'patch /purchase-orders/po-1': ok(order()) });
    await startApp(`${PAGE}/edit`);
    await type('Tracking number', 'TR-1');
    expect(screen.queryByLabelText(/^Title/)).toBeNull();
    await press('Save');
    await waitFor(() =>
      expect(sent('patch', '/purchase-orders/po-1')).toEqual({
        version: 1,
        contact_id: null,
        expected_on: '2027-01-20',
        shipping_method: null,
        tracking_reference: 'TR-1',
      }),
    );
  });

  it('that is a draft also shows what of its request it leaves out', async () => {
    const [sensors] = order().lines;
    const draft = order({ status: 'draft', lines: [sensors!] });
    answerProcurement({
      ...DELIVERY_ROUTES,
      'get /purchase-orders/po-1': ok(draft),
      'patch /purchase-orders/po-1': ok(draft),
    });
    await startApp(`${PAGE}/edit`);
    const cable = await screen.findByLabelText('Quantity to order: Shielded cable');
    expect(cable.props.value).toBe('');
    await type('Quantity to order: Pressure sensor', '2');
    await press('Save');
    await waitFor(() =>
      expect(sent('patch', '/purchase-orders/po-1')).toMatchObject({
        version: 1,
        lines: [{ request_line_id: 'pl-1', quantity: '2', unit_price: '250' }],
      }),
    );
  });

  it('is opened for changes with why', async () => {
    answerProcurement({
      ...DELIVERY_ROUTES,
      'post /purchase-orders/po-1/actions/revise': ok(order({ status: 'draft', revision_no: 2 })),
    });
    await startApp(PAGE);
    await press('Open for changes');
    await type('Reason, required', 'Fewer sensors');
    await press('Open for changes', 1);
    await waitFor(() =>
      expect(sent('post', '/purchase-orders/po-1/actions/revise')).toEqual({
        version: 1,
        reason: 'Fewer sensors',
      }),
    );
  });

  it('shows what came and was billed, without prices to whoever only receives', async () => {
    const bare = order({
      total: null,
      committed: null,
      delivery_cost: null,
      lines_total: null,
      can_manage: false,
      can_view_prices: false,
      lines: order().lines.map((line) => ({
        ...line,
        unit_price: null,
        amount: null,
        received_quantity: '3.0000',
      })),
    });
    answerProcurement(
      { ...DELIVERY_ROUTES, 'get /purchase-orders/po-1': ok(bare) },
      { 'procurement.view': 'organization', 'procurement.receipts.create': 'organization' },
    );
    await startApp(PAGE);
    expect(await screen.findByText('Came: 3 PCS')).toBeOnTheScreen();
    expect(screen.queryByText(/EGP/)).toBeNull();
    expect(hidden('Receive goods')).toBe(false);
    expect(hidden('Enter its invoice')).toBe(true);
    expect(requestsTo('get', '/supplier-invoices')).toHaveLength(0);
  });
});

it('lists the orders that are on the way', async () => {
  answerProcurement({ ...DELIVERY_ROUTES, 'get /purchase-orders': page([order()]) });
  await startApp('/procurement/orders');
  await mark('Which orders: On the way');
  await waitFor(() =>
    expect(asked('/purchase-orders')).toMatchObject({ status: ['sent', 'partially_received'] }),
  );
});
