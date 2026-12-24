import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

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
import { account, added, MANAGER, ME, ok, PRICE, supplier } from './procurementFixtures';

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

const PAGE = '/procurement/suppliers/s-1';
const { 'procurement.suppliers.approve': _, ...OFFICER } = MANAGER;

describe('the suppliers', () => {
  it('are found by where they stand', async () => {
    answerProcurement();
    const router = await startApp('/procurement');
    await press('Suppliers');
    expect(await screen.findByText('Nile Cables')).toBeOnTheScreen();
    await mark(/Not reviewed$/);
    await waitFor(() =>
      expect(asked('/suppliers')).toMatchObject({
        approval_status: 'unreviewed',
        status: 'active',
      }),
    );
    await press(/^Nile Cables/);
    await waitFor(() => expect(router.getPathname()).toBe(PAGE));
  });

  it('are added, and another of the same name is asked about first', async () => {
    let tries = 0;
    answerProcurement({
      'post /suppliers': () => {
        tries += 1;
        return tries > 1
          ? added(supplier())
          : {
              status: 409,
              data: {
                error: {
                  code: 'procurement.supplier_exists',
                  message: 'exists',
                  details: [
                    { field: 'name_en', code: 'x', message: 'x', params: { number: 'SUP-9' } },
                  ],
                },
              },
            };
      },
    });
    const question = confirmWith('They are different');
    const router = await startApp('/procurement/suppliers/new');
    await type('Name in English', 'Nile Cables');
    await type('Paid within (days)', '30');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe(PAGE));
    expect(question.mock.calls[0]?.[1]).toContain('SUP-9');
    expect(sent('post', '/suppliers')).toMatchObject({
      name_en: 'Nile Cables',
      name_ar: null,
      payment_terms_days: 30,
      currency_code: null,
      category_ids: [],
      allow_same_name: true,
    });
  });
});

describe('the approved list', () => {
  it('takes a supplier with a note, or refuses one with a reason', async () => {
    answerProcurement({
      'post /suppliers/s-1/actions/approve': ok(supplier({ approval_status: 'approved' })),
      'post /suppliers/s-1/actions/refuse': ok(supplier({ approval_status: 'refused' })),
    });
    await startApp(PAGE);
    await press('Approve the supplier');
    await press('Approve');
    await waitFor(() =>
      expect(sent('post', '/suppliers/s-1/actions/approve')).toEqual({ version: 1, note: null }),
    );
    await press("Don't approve the supplier");
    await type('Reason, required', 'No certificate');
    await press("Don't approve");
    await waitFor(() =>
      expect(sent('post', '/suppliers/s-1/actions/refuse')).toEqual({
        version: 1,
        note: 'No certificate',
      }),
    );
  });

  it('is not for whoever may only change suppliers', async () => {
    answerProcurement(
      { 'get /suppliers/s-1': ok(supplier({ can_approve: false, can_view_prices: false })) },
      OFFICER,
    );
    await startApp(PAGE);
    expect(await screen.findByRole('button', { name: 'Edit' })).toBeOnTheScreen();
    expect(hidden('Approve the supplier')).toBe(true);
    expect(screen.queryByRole('tab', { name: 'Prices' })).toBeNull();
  });
});

describe('what is known about a supplier', () => {
  it('has its prices, which open to be changed', async () => {
    answerProcurement({ 'patch /supplier-prices/pr-1': ok(PRICE) });
    const router = await startApp(PAGE);
    await fireEvent.press(await screen.findByRole('tab', { name: 'Prices' }));
    await press(/^Pressure sensor/);
    await waitFor(() => expect(router.getPathname()).toBe('/procurement/prices/pr-1'));
    expect(await screen.findByDisplayValue('125.5')).toBeOnTheScreen();
    await type('Price of one, required', '130');
    await press('Save');
    await waitFor(() =>
      expect(sent('patch', '/supplier-prices/pr-1')).toEqual({
        version: 1,
        supplier_part_number: 'NC-9',
        unit_price: '130',
        min_quantity: '10',
        lead_time_days: null,
        valid_from: '2026-12-01',
        valid_until: null,
      }),
    );
  });

  it('has its evaluations, each part from 1 to 5', async () => {
    answerProcurement({ 'post /suppliers/s-1/evaluations': added({}) });
    await startApp(`${PAGE}/evaluations/new`);
    for (const part of ['Quality', 'Delivery', 'Price', 'Service']) {
      await choose(new RegExp(`^${part}, required`), '4');
    }
    await press('Save');
    await waitFor(() =>
      expect(sent('post', '/suppliers/s-1/evaluations')).toMatchObject({
        quality: 4,
        delivery: 4,
        price: 4,
        service: 4,
        comment: null,
      }),
    );
  });
});

describe('a bank account', () => {
  const ACT = '/supplier-bank-accounts/ba-1/actions';

  it('is asked for by one person', async () => {
    answerProcurement({ 'post /supplier-bank-accounts': added(account({ requested_by: ME })) });
    const router = await startApp('/procurement/bank-accounts/new?supplierId=s-1');
    await type('Bank, required', 'Synthetic Bank');
    await type('Account holder, required', 'Nile Cables');
    await type(/number, required$/i, 'EG00 SYN0 0001');
    await press('Ask for approval');
    await waitFor(() => expect(router.getPathname()).toBe('/procurement/bank-accounts/ba-1'));
    expect(sent('post', '/supplier-bank-accounts')).toMatchObject({
      supplier_id: 's-1',
      replaces_id: null,
      number: 'EG00SYN00001',
    });
  });

  it('is approved by another, who is told what to check', async () => {
    answerProcurement({ [`post ${ACT}/approve`]: ok(account({ status: 'approved' })) });
    await startApp('/procurement/bank-accounts');
    await press(/^Nile Cables/);
    expect(asked('/supplier-bank-accounts')).toMatchObject({ status: 'pending' });
    expect(await screen.findByText('Check it with the supplier')).toBeOnTheScreen();
    await press('Approve');
    await press('Approve', 1);
    await waitFor(() => expect(sent('post', `${ACT}/approve`)).toEqual({ version: 1, note: null }));
  });

  it('is not approved by whoever asked, who may take it back', async () => {
    answerProcurement({
      'get /supplier-bank-accounts/ba-1': ok(account({ requested_by: ME })),
      [`post ${ACT}/cancel`]: ok(account({ requested_by: ME, status: 'cancelled' })),
    });
    confirmWith('Take back the request');
    await startApp('/procurement/bank-accounts/ba-1');
    expect(await screen.findByText('Somebody else decides')).toBeOnTheScreen();
    expect(hidden('Approve')).toBe(true);
    await press('Take back the request');
    await waitFor(() => expect(sent('post', `${ACT}/cancel`)).toEqual({ version: 1 }));
  });

  it('shows its number only when asked', async () => {
    answerProcurement({
      'get /supplier-bank-accounts/ba-1/number': ok({ number: 'EG00SYN00001' }),
    });
    confirmWith('Show');
    await startApp('/procurement/bank-accounts/ba-1');
    await screen.findByText('Synthetic Bank');
    expect(requestsTo('get', '/supplier-bank-accounts/ba-1/number')).toHaveLength(0);
    await press('Show the account number');
    expect(await screen.findByText(/EG00/)).toBeOnTheScreen();
  });
});

it('keeps prices and bank accounts from whoever only sees purchases', async () => {
  answerProcurement(
    { 'get /suppliers': page([]) },
    { 'procurement.view': 'own', 'procurement.requests.create': 'own' },
  );
  await startApp('/procurement');
  expect(await screen.findByRole('button', { name: 'Purchase requests' })).toBeOnTheScreen();
  expect(hidden('Price lists')).toBe(true);
  expect(hidden('Supplier bank accounts')).toBe(true);
  expect(hidden('Supplier categories')).toBe(true);
});
