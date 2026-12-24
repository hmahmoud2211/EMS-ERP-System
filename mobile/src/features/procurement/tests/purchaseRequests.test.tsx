import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { requestsTo } from '@tests/utils/mockApi';
import { screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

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
import { added, MANAGER, ME, ok } from './procurementFixtures';
import { APPROVED, PURCHASING_ROUTES, request } from './purchasingFixtures';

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

const PAGE = '/procurement/requests/pq-1';
const NEW = '/procurement/requests/new';

describe('asking for a purchase', () => {
  it('names products and describes the rest', async () => {
    answerProcurement({ ...PURCHASING_ROUTES, 'post /purchase-requests': added(request()) });
    const router = await startApp(NEW);
    await type('What for, required', 'Pump station sensors');
    await choose(/^Department, required/, /^Operations/);
    await choose(/^Currency of the expected prices/, /^EGP/);
    await choose(/^Product, required/, /^Pressure sensor/);
    await type(/^Quantity/, '4');
    await type('Expected price of one', '120');
    await press('Done');
    expect(await screen.findByRole('button', { name: /^Pressure sensor.*4 PCS/ })).toBeTruthy();
    await press('Add a line');
    await mark('Something else');
    await type('Description, required', 'Shielded cable');
    await choose(/^Unit, required/, /^Metre/);
    await type(/^Quantity/, '50.5');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe(PAGE));
    expect(sent('post', '/purchase-requests')).toEqual({
      title: 'Pump station sensors',
      department_id: 'd-1',
      needed_by: null,
      currency_code: 'EGP',
      reason: null,
      lines: [
        { product_id: 'p-1', quantity: '4', estimated_unit_price: '120', note: null },
        {
          description: 'Shielded cable',
          unit_id: 'u-2',
          quantity: '50.5',
          estimated_unit_price: null,
          note: null,
        },
      ],
    });
  });

  it('counts whole pieces whole', async () => {
    answerProcurement(PURCHASING_ROUTES);
    await startApp(NEW);
    await choose(/^Product, required/, /^Pressure sensor/);
    await type(/^Quantity/, '1.5');
    await press('Save');
    expect(await screen.findByText('Enter a whole number above zero.')).toBeOnTheScreen();
    expect(requestsTo('post', '/purchase-requests')).toHaveLength(0);
  });

  it('is described by whoever doesn’t see the catalogue, for a department', async () => {
    const { 'inventory.view': _, ...asker } = MANAGER;
    answerProcurement(PURCHASING_ROUTES, asker);
    await startApp(NEW);
    expect(await screen.findByLabelText('Description, required')).toBeOnTheScreen();
    expect(screen.queryByRole('radio', { name: 'A warehouse' })).toBeNull();
    expect(screen.queryByRole('radio', { name: 'A product of the catalogue' })).toBeNull();
    expect(requestsTo('get', '/products')).toHaveLength(0);
  });
});

describe('a purchase request', () => {
  it('is found by where it stands, or by who asked', async () => {
    answerProcurement(PURCHASING_ROUTES);
    await startApp('/procurement/requests');
    await screen.findByText('Pump station sensors');
    await mark(/Mine$/);
    await waitFor(() =>
      expect(asked('/purchase-requests')).toMatchObject({ requested_by_id: ME.id }),
    );
    await mark(/Being prepared$/);
    await waitFor(() =>
      expect(asked('/purchase-requests')).toMatchObject({ status: ['draft', 'returned'] }),
    );
  });

  it('is sent for approval', async () => {
    answerProcurement({
      ...PURCHASING_ROUTES,
      'post /purchase-requests/pq-1/actions/submit': ok(request({ status: 'in_review' })),
    });
    await startApp(PAGE);
    expect(await screen.findByText('Not every line has an expected price')).toBeOnTheScreen();
    await press('Send for approval');
    await waitFor(() =>
      expect(sent('post', '/purchase-requests/pq-1/actions/submit')).toEqual({
        version: 1,
        request_type_id: null,
      }),
    );
  });

  it('is changed without what it is for, which was chosen once', async () => {
    answerProcurement({ ...PURCHASING_ROUTES, 'patch /purchase-requests/pq-1': ok(request()) });
    await startApp(`${PAGE}/edit`);
    await type('What for, required', 'Sensors');
    expect(hidden(/^Department/)).toBe(true);
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', '/purchase-requests/pq-1')).toHaveLength(1));
    const body = sent('patch', '/purchase-requests/pq-1');
    expect(body).toMatchObject({
      version: 1,
      title: 'Sensors',
      lines: [
        { product_id: 'p-1', quantity: '4', estimated_unit_price: '120' },
        { description: 'Shielded cable', unit_id: 'u-2', quantity: '50.5' },
      ],
    });
    expect(body).not.toHaveProperty('department_id');
  });

  it('asks suppliers for quotations once it is approved, and is cancelled with a reason', async () => {
    answerProcurement({
      ...PURCHASING_ROUTES,
      'get /purchase-requests/pq-1': ok(APPROVED),
      'post /purchase-requests/pq-1/actions/cancel': ok(request({ status: 'cancelled' })),
    });
    const router = await startApp(PAGE);
    expect(await screen.findByText('Requests for quotation')).toBeOnTheScreen();
    expect(asked('/rfqs')).toMatchObject({ purchase_request_id: 'pq-1' });
    expect(hidden('Edit the request')).toBe(true);
    await press('Cancel the request');
    await type('Reason, required', 'Not needed');
    await press('Cancel the request', 1);
    await waitFor(() =>
      expect(sent('post', '/purchase-requests/pq-1/actions/cancel')).toEqual({
        version: 1,
        reason: 'Not needed',
      }),
    );
    await press('Ask suppliers for quotations');
    await waitFor(() => expect(router.getPathname()).toBe('/procurement/rfqs/new'));
  });

  it('is read by an approver without a grant of the module, who may only decide', async () => {
    answerProcurement(
      {
        ...PURCHASING_ROUTES,
        'get /purchase-requests/pq-1': ok(request({ status: 'in_review', can_manage: false })),
      },
      {},
    );
    await startApp(PAGE);
    expect(await screen.findByText('Shielded cable')).toBeOnTheScreen();
    expect(hidden('Edit the request')).toBe(true);
    expect(hidden('Send for approval')).toBe(true);
  });
});
