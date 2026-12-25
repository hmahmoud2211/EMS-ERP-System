import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { DELIVERY_ROUTES, invoice, order, orderLine, receipt } from './deliveryFixtures';
import { answerProcurement, asked, choose, hidden, press, sent, type } from './procurementApp';
import { added, AT, BUYER, MANAGER, ok } from './procurementFixtures';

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

const NEW = '/procurement/invoices/new';
const PAGE = '/procurement/invoices/si-1';
const EXCEPTION = invoice({
  status: 'exception',
  can_decide: true,
  problems: [
    {
      problem: 'quantity_over_received',
      order_line_id: 'ol-1',
      billed: '4.0000',
      expected: '3.0000',
    },
    {
      problem: 'price_over_order',
      order_line_id: 'ol-1',
      billed: '260.0000',
      expected: '250.0000',
    },
    { problem: 'charge_not_ordered', order_line_id: null, billed: '60.0000', expected: null },
  ],
});

describe('entering a supplier’s invoice', () => {
  it('starts with what came at the order’s prices, and is typed as the paper says', async () => {
    answerProcurement({
      ...DELIVERY_ROUTES,
      'get /purchase-orders/po-1': ok(
        order({ lines: [orderLine({ received_quantity: '3.0000' })] }),
      ),
      'post /supplier-invoices': added(EXCEPTION),
      'get /supplier-invoices/si-1': ok(EXCEPTION),
    });
    const router = await startApp(`${NEW}?purchaseOrderId=po-1`);
    expect(await screen.findByDisplayValue('3')).toBeOnTheScreen();
    await type("The supplier's number, required", 'NC-2026-9');
    await type('Price of one: Pressure sensor', '260');
    await type('Tax, required', '109.2');
    await type('Total with tax, required', '889.2');
    await press('Enter and compare');
    await waitFor(() => expect(router.getPathname()).toBe(PAGE));
    expect(sent('post', '/supplier-invoices')).toMatchObject({
      supplier_invoice_no: 'NC-2026-9',
      purchase_order_id: 'po-1',
      currency_code: 'EGP',
      due_date: null,
      lines: [{ order_line_id: 'ol-1', quantity: '3', unit_price: '260' }],
      charges: [],
      tax_total: '109.2',
      total: '889.2',
    });
    expect(await screen.findByText("It doesn't match, and waits for a decision")).toBeOnTheScreen();
  });

  it('may be for charges alone, and says when the total is wrong', async () => {
    const details = [{ field: 'total', code: 'incorrect', message: 'Wrong', params: {} }];
    answerProcurement({
      ...DELIVERY_ROUTES,
      'post /supplier-invoices': {
        status: 422,
        data: { error: { code: 'validation_error', message: 'Check the fields', details } },
      },
    });
    await startApp(NEW);
    await press('An invoice for no order');
    await choose(/^Supplier, required/, /^Nile Cables/);
    await choose(/^Currency, required/, /^EGP/);
    await type("The supplier's number, required", 'CB-1');
    await choose(/^What for, required/, 'Customs');
    await type('Amount before tax, required', '500');
    await type('Tax, required', '0');
    await type('Total with tax, required', '400');
    await press('Enter and compare');
    expect(await screen.findByText(/don't come to this total/)).toBeOnTheScreen();
    expect(sent('post', '/supplier-invoices')).toMatchObject({
      supplier_id: 's-1',
      lines: [],
      charges: [{ kind: 'customs', amount: '500', description: null }],
    });
  });
});

describe('an invoice that doesn’t match', () => {
  const routes = { ...DELIVERY_ROUTES, 'get /supplier-invoices/si-1': ok(EXCEPTION) };

  it('says why, and is accepted as it is', async () => {
    answerProcurement({
      ...routes,
      'post /supplier-invoices/si-1/actions/approve': ok(invoice({ status: 'approved' })),
    });
    await startApp(PAGE);
    expect(
      await screen.findByText(/Pressure sensor: 4 PCS billed, 3 PCS came\./),
    ).toBeOnTheScreen();
    expect(screen.getByText(/ordered at .*250/)).toBeOnTheScreen();
    await press('Accept as it is');
    await press('Accept as it is', 1);
    await waitFor(() =>
      expect(sent('post', '/supplier-invoices/si-1/actions/approve')).toEqual({
        version: 1,
        note: null,
      }),
    );
  });

  it('is rejected only with why', async () => {
    answerProcurement({
      ...routes,
      'post /supplier-invoices/si-1/actions/reject': ok(invoice({ status: 'rejected' })),
    });
    await startApp(PAGE);
    await press('Reject');
    await type('Reason, required', 'Wrong price');
    await press('Reject', 1);
    await waitFor(() =>
      expect(sent('post', '/supplier-invoices/si-1/actions/reject')).toEqual({
        version: 1,
        note: 'Wrong price',
      }),
    );
  });

  it('isn’t decided by whoever had a part in it', async () => {
    answerProcurement({
      ...routes,
      'get /supplier-invoices/si-1': ok({ ...EXCEPTION, can_decide: false }),
    });
    await startApp(PAGE);
    expect(await screen.findByText(/somebody else accepts or rejects it/)).toBeOnTheScreen();
    expect(hidden('Accept as it is')).toBe(true);
    expect(hidden('Compare again')).toBe(false);
  });
});

describe('the charges of an invoice', () => {
  it('are spread over the goods that they were paid for', async () => {
    answerProcurement({
      ...DELIVERY_ROUTES,
      'post /supplier-invoices/si-1/actions/spread-charges': ok(invoice()),
    });
    await startApp(`${PAGE}/spread`);
    await choose(/^Goods receipts, required/, /^GR-00001/);
    await press('Spread');
    await waitFor(() =>
      expect(sent('post', '/supplier-invoices/si-1/actions/spread-charges')).toEqual({
        version: 1,
        goods_receipt_ids: ['gr-1'],
        basis: 'value',
      }),
    );
    expect(asked('/goods-receipts')).toMatchObject({ purchase_order_id: 'po-1' });
  });

  it('show on the goods that took them', async () => {
    const landed = {
      id: 'lc-1',
      basis: 'value' as const,
      exchange_rate: '1',
      total: { amount: '60.0000', currency: 'EGP' },
      spread_by: BUYER,
      created_at: AT,
      lines: [
        {
          receipt_line_id: 'gl-1',
          goods_receipt: { id: 'gr-1', number: 'GR-00001' },
          product: receipt().lines[0]!.product,
          amount: '60.0000',
          stock_value: '45.0000',
        },
      ],
    };
    answerProcurement({
      ...DELIVERY_ROUTES,
      'get /supplier-invoices/si-1': ok(invoice({ landed_cost: landed })),
    });
    await startApp(PAGE);
    expect(await screen.findByText(/Added to the stock: .*45/)).toBeOnTheScreen();
    expect(hidden('Spread the charges over goods')).toBe(true);
    expect(hidden('Take the charges off the goods')).toBe(false);
  });
});

describe('the match tolerances', () => {
  const settings = { quantity_tolerance_percent: '0.00', price_tolerance_percent: '2.50' };
  const routes = { ...DELIVERY_ROUTES, 'get /procurement-settings': ok(settings) };

  it('are set by whoever decides on exceptions', async () => {
    answerProcurement({ ...routes, 'put /procurement-settings': ok(settings) });
    await startApp('/procurement/tolerances');
    expect(await screen.findByDisplayValue('2.5')).toBeOnTheScreen();
    await type(/^Quantity over what came/, '1');
    await press('Save');
    await waitFor(() => expect(requestsTo('put', '/procurement-settings')).toHaveLength(1));
    expect(JSON.parse(String(requestsTo('put', '/procurement-settings')[0]?.data))).toEqual({
      quantity_tolerance_percent: '1',
      price_tolerance_percent: '2.5',
    });
  });

  it('are only read by the others', async () => {
    const { 'procurement.match_exceptions.approve': _, ...others } = MANAGER;
    answerProcurement(routes, others);
    await startApp('/procurement/tolerances');
    expect(await screen.findByDisplayValue('2.5')).toBeDisabled();
    expect(hidden('Save')).toBe(true);
  });
});

it('opens the exceptions from the module, also for whoever sees only invoices', async () => {
  answerProcurement(
    { ...DELIVERY_ROUTES, 'get /supplier-invoices': page([EXCEPTION]) },
    {
      'procurement.supplier_invoices.view': 'organization',
      'procurement.match_exceptions.approve': 'organization',
    },
  );
  await startApp('/procurement');
  await press(/^Match exceptions/);
  expect(await screen.findByText(/NC-2026-9/)).toBeOnTheScreen();
  expect(asked('/supplier-invoices')).toMatchObject({ status: 'exception' });
  expect(requestsTo('get', '/suppliers')).toHaveLength(0);
});
