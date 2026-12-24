import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { requestsTo } from '@tests/utils/mockApi';
import { screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { inOrder } from '../utils/comparison';
import { answerProcurement, choose, hidden, press, sent, type } from './procurementApp';
import { added, AT, BUYER, MANAGER, NILE, ok } from './procurementFixtures';
import {
  APPROVED,
  comparison,
  LOWEST,
  offer,
  PURCHASING_ROUTES,
  QUOTATION,
  rfq,
} from './purchasingFixtures';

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

const PAGE = '/procurement/rfqs/rq-1';
const COMPARE = `${PAGE}/compare`;

describe('a request for quotation', () => {
  it('starts with all that the purchase request needs', async () => {
    answerProcurement({
      ...PURCHASING_ROUTES,
      'get /purchase-requests/pq-1': ok(APPROVED),
      'post /rfqs': added(rfq({ status: 'draft' })),
    });
    const router = await startApp('/procurement/rfqs/new?purchaseRequestId=pq-1');
    expect(await screen.findByDisplayValue('Pump station sensors')).toBeOnTheScreen();
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe(PAGE));
    expect(sent('post', '/rfqs')).toEqual({
      purchase_request_id: 'pq-1',
      title: 'Pump station sensors',
      respond_by: null,
      notes: null,
      request_line_ids: ['pl-1', 'pl-2'],
      suppliers: [],
    });
  });

  it('is marked as sent, and then only its last day changes', async () => {
    answerProcurement({
      ...PURCHASING_ROUTES,
      'get /rfqs/rq-1': ok(rfq({ status: 'draft', quotation_count: 0 })),
      'post /rfqs/rq-1/actions/send': ok(rfq()),
    });
    confirmWith('Mark as sent');
    await startApp(PAGE);
    await press('Mark as sent');
    await waitFor(() => expect(sent('post', '/rfqs/rq-1/actions/send')).toEqual({ version: 1 }));
  });

  it('that suppliers have sends only the day', async () => {
    answerProcurement({ ...PURCHASING_ROUTES, 'patch /rfqs/rq-1': ok(rfq()) });
    await startApp(`${PAGE}/edit`);
    expect(await screen.findByText('Change the last day to answer')).toBeOnTheScreen();
    expect(screen.queryByLabelText(/^Title/)).toBeNull();
    await press('Save');
    await waitFor(() =>
      expect(sent('patch', '/rfqs/rq-1')).toEqual({ version: 1, respond_by: '2027-01-05' }),
    );
  });

  it('asks one more supplier', async () => {
    answerProcurement({ ...PURCHASING_ROUTES, 'post /rfqs/rq-1/suppliers': added(rfq()) });
    await startApp(`${PAGE}/ask`);
    await choose(/^Supplier, required/, /^Nile Cables/);
    await press('Ask');
    await waitFor(() =>
      expect(sent('post', '/rfqs/rq-1/suppliers')).toEqual({
        supplier_id: 's-1',
        contact_id: null,
      }),
    );
  });

  it('keeps that a supplier won’t quote', async () => {
    answerProcurement({
      ...PURCHASING_ROUTES,
      'post /rfqs/rq-1/suppliers/as-2/actions/decline': ok(rfq()),
    });
    await startApp(PAGE);
    await press(/^Delta Supply/);
    await press("It won't quote");
    await type('What it said (optional)', 'Out of stock');
    await press("It won't quote");
    await waitFor(() =>
      expect(sent('post', '/rfqs/rq-1/suppliers/as-2/actions/decline')).toEqual({
        note: 'Out of stock',
      }),
    );
  });
});

describe('a supplier’s quotation', () => {
  const NEW = `${PAGE}/quotations/new?supplierId=s-1`;

  it('has a price for each line it quoted, in the supplier’s currency', async () => {
    answerProcurement({ ...PURCHASING_ROUTES, 'post /supplier-quotations': added(QUOTATION) });
    const router = await startApp(NEW);
    await type('Price of one: Pressure sensor', '250');
    await type('Note: Pressure sensor', 'Synthetic make');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/procurement/quotations/q-1'));
    expect(sent('post', '/supplier-quotations')).toMatchObject({
      rfq_id: 'rq-1',
      supplier_id: 's-1',
      currency_code: 'EGP',
      delivery_cost: '0',
      lines: [{ rfq_line_id: 'rl-1', unit_price: '250', note: 'Synthetic make' }],
    });
    expect(await screen.findByText('Not quoted')).toBeOnTheScreen();
  });

  it('isn’t kept without any price', async () => {
    answerProcurement(PURCHASING_ROUTES);
    await startApp(NEW);
    await screen.findByLabelText('Price of one: Pressure sensor');
    await press('Save');
    expect(await screen.findByText('Fill in at least one price.')).toBeOnTheScreen();
    expect(requestsTo('post', '/supplier-quotations')).toHaveLength(0);
  });

  it('shows what the API says of a price on its line', async () => {
    answerProcurement({
      ...PURCHASING_ROUTES,
      'patch /supplier-quotations/q-1': {
        status: 422,
        data: {
          error: {
            code: 'validation_error',
            message: 'Check the fields',
            details: [
              {
                field: 'lines.0.unit_price',
                code: 'out_of_range',
                message: 'Too much',
                params: {},
              },
            ],
          },
        },
      },
    });
    await startApp('/procurement/quotations/q-1/edit');
    await type('Price of one: Pressure sensor', '999999999');
    await press('Save');
    expect(await screen.findByText('Too much')).toBeOnTheScreen();
  });
});

describe('the comparison', () => {
  it('puts complete quotations first, the lowest on top', () => {
    const partial = offer({ id: 'q-3', is_complete: false, compared_total: '10' });
    const unknown = offer({ id: 'q-4', compared_total: null });
    expect(inOrder([partial, unknown, offer(), LOWEST]).map(({ id }) => id)).toEqual([
      'q-2',
      'q-1',
      'q-4',
      'q-3',
    ]);
  });

  it('selects one with why, as it was read', async () => {
    answerProcurement({
      ...PURCHASING_ROUTES,
      'post /rfqs/rq-1/actions/select': ok(rfq({ status: 'closed' })),
    });
    await startApp(COMPARE);
    expect(await screen.findByText(/compared in EGP/)).toBeOnTheScreen();
    expect(screen.getByText('Lowest')).toBeOnTheScreen();
    await press('Select Nile Cables');
    expect(await screen.findByText(/It isn't the lowest/)).toBeOnTheScreen();
    await type('Why this one, required', 'Delivers sooner');
    await press('Select');
    await waitFor(() =>
      expect(sent('post', '/rfqs/rq-1/actions/select')).toEqual({
        version: 5,
        quotation_id: 'q-1',
        reason: 'Delivers sooner',
      }),
    );
  });

  it('says when a currency has no rate, and offers no expired or refused one', async () => {
    answerProcurement({
      ...PURCHASING_ROUTES,
      'get /rfqs/rq-1/comparison': ok(
        comparison({
          currencies_without_rate: ['USD'],
          quotations: [
            offer({ is_expired: true }),
            { ...LOWEST, compared_total: null, is_lowest: false, approval_status: 'refused' },
          ],
        }),
      ),
    });
    await startApp(COMPARE);
    expect(await screen.findByText('No exchange rate')).toBeOnTheScreen();
    expect(hidden(/^Select /)).toBe(true);
  });

  it('shows who was selected, by whom, and why', async () => {
    answerProcurement({
      ...PURCHASING_ROUTES,
      'get /rfqs/rq-1/comparison': ok(
        comparison({
          status: 'closed',
          selection: { quotation_id: 'q-1', supplier: NILE, selected_by: BUYER, selected_at: AT },
          selection_reason: 'Delivers sooner',
        }),
      ),
    });
    await startApp(COMPARE);
    expect(await screen.findByText('Delivers sooner')).toBeOnTheScreen();
    expect(screen.getByText('Sami Buyer')).toBeOnTheScreen();
    expect(hidden(/^Select /)).toBe(true);
  });

  it('is not for whoever doesn’t see prices', async () => {
    const { 'procurement.prices.view': _, ...others } = MANAGER;
    answerProcurement(PURCHASING_ROUTES, others);
    await startApp(COMPARE);
    await waitFor(() => expect(requestsTo('get', '/rfqs/rq-1/comparison')).toHaveLength(0));
    expect(screen.queryByText('Nile Cables')).toBeNull();
  });
});
