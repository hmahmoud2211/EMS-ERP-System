import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { scan } from '@tests/utils/fakeCamera';
import { requestsTo } from '@tests/utils/mockApi';
import { screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import {
  DELIVERY_ROUTES,
  DRIVE,
  DRIVE_LINE,
  order,
  orderLine,
  receipt,
  RETURN,
} from './deliveryFixtures';
import { answerProcurement, choose, hidden, press, sent, type } from './procurementApp';
import { added, ok, SENSOR } from './procurementFixtures';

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

jest.mock('expo-camera', () =>
  jest.requireActual<typeof import('@tests/utils/fakeCamera')>('@tests/utils/fakeCamera'),
);

const RECEIVE = '/procurement/receipts/new?purchaseOrderId=po-1';
const PAGE = '/procurement/receipts/gr-1';

describe('receiving goods', () => {
  it('counts what came, scans the serial numbers, and leaves the rest expected', async () => {
    answerProcurement({
      ...DELIVERY_ROUTES,
      'get /purchase-orders/po-1': ok(order({ lines: [...order().lines, DRIVE_LINE] })),
      'get /products/by-barcode': ok(DRIVE),
      'post /goods-receipts': added(receipt()),
    });
    const router = await startApp(RECEIVE);
    await type('Delivery note', 'DN-5');
    await choose(/^Put into bin/, /^Bin A1/);
    await press(/^Pressure sensor/);
    await press('All of it: Pressure sensor');
    await press('Scan a product');
    await scan('DRIVE-1');
    await press('Scan a serial number');
    await scan('SYN-1');
    await press('Receive');
    await waitFor(() => expect(router.getPathname()).toBe(PAGE));
    expect(sent('post', '/goods-receipts')).toMatchObject({
      purchase_order_id: 'po-1',
      warehouse_id: 'w-1',
      delivery_note: 'DN-5',
      lines: [
        { order_line_id: 'ol-1', quantity: '4', location_id: 'l-1', serial_numbers: [] },
        { order_line_id: 'ol-3', quantity: '1', location_id: 'l-1', serial_numbers: ['SYN-1'] },
      ],
    });
    expect(requestsTo('post', '/goods-receipts')[0]?.headers['Idempotency-Key']).toBeTruthy();
  });

  it('refuses more than is expected, nothing at all, and goods without a bin', async () => {
    answerProcurement({
      ...DELIVERY_ROUTES,
      'get /purchase-orders/po-1': ok(
        order({ lines: [orderLine({ received_quantity: '1.0000' })] }),
      ),
    });
    await startApp(RECEIVE);
    await screen.findByRole('button', { name: 'Receive' });
    await press('Receive');
    expect(await screen.findByText('Say how much of something came.')).toBeOnTheScreen();
    await press(/^Pressure sensor/);
    await type(/^Quantity/, '4');
    await press('Receive');
    expect(await screen.findByText('Only 3 is still expected.')).toBeOnTheScreen();
    expect(requestsTo('post', '/goods-receipts')).toHaveLength(0);
  });

  it('says that a scanned product isn’t on the order', async () => {
    answerProcurement({
      ...DELIVERY_ROUTES,
      'get /products/by-barcode': ok({ ...SENSOR, id: 'p-9', name_en: 'Valve' }),
    });
    await startApp(RECEIVE);
    await press('Scan a product');
    await scan('VALVE-1');
    expect(
      await screen.findByText('Nothing more of Valve is expected on this order.'),
    ).toBeOnTheScreen();
  });

  it('asks which order, and opens none that is received in full', async () => {
    answerProcurement({
      ...DELIVERY_ROUTES,
      'get /purchase-orders/po-1': ok(order({ status: 'received' })),
    });
    await startApp('/procurement/receipts/new');
    await choose(/^Purchase order/, /^PO-00001/);
    expect(await screen.findByText('Nothing to receive')).toBeOnTheScreen();
  });
});

describe('what came', () => {
  it('is inspected, and what is rejected needs why', async () => {
    answerProcurement({
      ...DELIVERY_ROUTES,
      'post /goods-receipts/gr-1/inspections': added(receipt()),
    });
    await startApp(`${PAGE}/inspect`);
    await type('Accepted: Pressure sensor', '3');
    await type('Rejected: Pressure sensor', '2');
    await press('Save the inspection');
    expect(await screen.findByText('Only 4 is left of it.')).toBeOnTheScreen();
    await type('Rejected: Pressure sensor', '1');
    await press('Save the inspection');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await type('What is wrong with it, required', 'Cracked');
    await press('All of it is good: Pump drive');
    await press('Save the inspection');
    await waitFor(() =>
      expect(sent('post', '/goods-receipts/gr-1/inspections')).toMatchObject({
        warehouse_id: 'w-1',
        lines: [
          {
            receipt_line_id: 'gl-1',
            accepted_quantity: '3',
            rejected_quantity: '1',
            finding: 'Cracked',
            location_id: 'l-1',
          },
          {
            receipt_line_id: 'gl-2',
            accepted_quantity: '2',
            rejected_quantity: '0',
            finding: null,
            location_id: null,
          },
        ],
      }),
    );
  });

  it('goes back by its serial numbers, for a reason', async () => {
    answerProcurement({ ...DELIVERY_ROUTES, 'post /purchase-returns': added(RETURN) });
    const router = await startApp(`${PAGE}/return`);
    await choose(/^Why, required/, 'Damaged');
    await press(/^Goes back: Not chosen/);
    await press('SYN-2');
    await press('Send back');
    await waitFor(() => expect(router.getPathname()).toBe('/procurement/returns/rt-1'));
    expect(sent('post', '/purchase-returns')).toMatchObject({
      goods_receipt_id: 'gr-1',
      reason: 'damaged',
      lines: [{ receipt_line_id: 'gl-2', quantity: '1', serial_numbers: ['SYN-2'] }],
    });
    expect(await screen.findByText('Pump drive')).toBeOnTheScreen();
  });

  it('shows what was found, and offers nothing more to inspect', async () => {
    const lines = receipt().lines.map((line, index) => ({
      ...line,
      accepted_quantity: index === 0 ? '3.0000' : '2.0000',
      rejected_quantity: index === 0 ? '1.0000' : '0.0000',
      returned_quantity: '1.0000',
    }));
    const inspection = {
      id: 'qi-1',
      inspected_on: '2026-12-24',
      inspected_by: null,
      note: null,
      purchase_return_id: null,
      created_at: '2026-12-24T08:00:00Z',
      lines: [
        {
          receipt_line_id: 'gl-1',
          accepted_quantity: '3',
          rejected_quantity: '1',
          finding: 'Cracked',
        },
      ],
    };
    answerProcurement({
      ...DELIVERY_ROUTES,
      'get /goods-receipts/gr-1': ok(receipt({ lines, inspections: [inspection] })),
    });
    await startApp(PAGE);
    expect(await screen.findByText('Pressure sensor: Cracked')).toBeOnTheScreen();
    // The rejected one went back. The other line's was good, and went back later.
    expect(screen.getByText('Accepted: 3 PCS · Rejected: 1 PCS')).toBeOnTheScreen();
    expect(screen.getByText('Accepted: 2 PCS · Sent back: 1 PCS')).toBeOnTheScreen();
    expect(hidden('Inspect the goods')).toBe(true);
    expect(hidden('Send goods back')).toBe(false);
  });
});
