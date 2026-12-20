import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { requestsTo } from '@tests/utils/mockApi';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { answerSales, press, sent, type } from './salesApp';
import { added, ENGINEER, line, NOW, ok, quotation, section } from './salesFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers({ now: NOW });
});
afterEach(async () => {
  await settleApp();
  jest.restoreAllMocks();
});

const ONE = '/quotations/q-1';
const choose = async (field: RegExp, name: string | RegExp) => {
  await press(field);
  await press(name);
};

describe('the quotation form', () => {
  it('a new one takes its customer and currency, then opens to build its bill', async () => {
    answerSales({ 'post /quotations': added(quotation()) });
    const router = await startApp('/sales/new');
    await type(/^Title/, 'Pumping station panels');
    await press('Save');
    expect((await screen.findAllByText('Fill in this field.')).length).toBeGreaterThan(0);
    await choose(/^Customer/, /^Delta Water/);
    await choose(/^Attention of/, /^Mona/);
    await choose(/^Currency/, /^EGP/);
    await fireEvent.press(await screen.findByRole('radio', { name: /A percentage/ }));
    await type(/^Discount in percent/, '120');
    await press('Save');
    expect(await screen.findByText(/Enter a percentage from 0 to 100/)).toBeOnTheScreen();
    await type(/^Discount in percent/, '5');
    await type(/^Tax in percent/, '14');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/sales/q-1'));
    const body = sent('post', '/quotations') as Record<string, unknown>;
    expect(body).toMatchObject({
      customer_id: 'c-1',
      contact_id: 'p-1',
      title: 'Pumping station panels',
      currency_code: 'EGP',
      discount_percent: '5',
      discount_amount: null,
      tax_percent: '14',
    });
    // Nobody chosen: whoever adds it is in charge.
    expect(body).not.toHaveProperty('owner_user_id');
  });

  it('an edited one keeps its customer and sends its version', async () => {
    answerSales({ [`patch ${ONE}`]: ok(quotation({ version: 4 })) });
    await startApp('/sales/q-1/edit');
    expect(await screen.findByLabelText(/^Title/)).toHaveDisplayValue('Pumping station panels');
    expect(screen.queryByRole('button', { name: /^Customer/ })).not.toBeOnTheScreen();
    await type(/^Payment terms/, 'Synthetic: 40% advance');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', ONE)).toHaveLength(1));
    const body = sent('patch', ONE) as Record<string, unknown>;
    expect(body).toMatchObject({ version: 3, payment_terms: 'Synthetic: 40% advance' });
    expect(body).not.toHaveProperty('customer_id');
  });
});

describe('a section', () => {
  it('is added last, then the quotation shows it', async () => {
    const after = quotation({}, { sections: [section(), section({ id: 'sc-2', position: 2 })] });
    answerSales({ [`post ${ONE}/sections`]: ok(after) });
    await startApp('/sales/q-1/sections/new');
    await type(/^Title/, 'Commissioning');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', `${ONE}/sections`)).toHaveLength(1));
    expect(sent('post', `${ONE}/sections`)).toEqual({ title: 'Commissioning' });
  });

  it('is deleted with its lines once confirmed', async () => {
    answerSales({ [`delete ${ONE}/sections/sc-1`]: ok(quotation({}, { sections: [] })) });
    await startApp('/sales/q-1/sections/sc-1');
    expect(await screen.findByLabelText(/^Title/)).toHaveDisplayValue('Field instruments');
    const alert = confirmWith('Delete');
    await press('Delete');
    expect(alert).toHaveBeenCalledWith(
      expect.anything(),
      'Its lines are deleted with it.',
      expect.anything(),
      expect.anything(),
    );
    await waitFor(() => expect(requestsTo('delete', `${ONE}/sections/sc-1`)).toHaveLength(1));
  });
});

describe('a line', () => {
  const added2 = quotation(
    {},
    { sections: [section({ lines: [line(), line({ id: 'ln-2', position: 2 })] })] },
  );

  it('takes its quantity, price, and cost, in the quotation currency', async () => {
    answerSales({ [`post ${ONE}/lines`]: ok(added2) });
    await startApp('/sales/q-1/lines/new?sectionId=sc-1');
    await type(/^Description/, 'Flow meter');
    await type(/^Quantity/, '0');
    await type('Unit, required', 'pcs');
    await type(/^Unit price \(EGP\)/, '1500.5');
    await type(/^Unit cost \(EGP\)/, '1100');
    await press('Save');
    expect(await screen.findByText(/Enter a quantity above zero/)).toBeOnTheScreen();
    await type(/^Quantity/, '2');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', `${ONE}/lines`)).toHaveLength(1));
    expect(sent('post', `${ONE}/lines`)).toEqual({
      section_id: 'sc-1',
      kind: 'equipment',
      description: 'Flow meter',
      unit: 'pcs',
      quantity: '2',
      unit_price: '1500.5',
      unit_cost: '1100',
    });
  });

  it('never sends a cost from whoever may not see costs', async () => {
    const own = quotation({ can_see_costs: false }, { cost_total: undefined });
    answerSales({ [`get ${ONE}`]: ok(own), [`post ${ONE}/lines`]: ok(added2) }, ENGINEER);
    await startApp('/sales/q-1/lines/new?sectionId=sc-1');
    await type(/^Description/, 'Flow meter');
    await type(/^Quantity/, '2');
    await type('Unit, required', 'pcs');
    await type(/^Unit price/, '1500');
    expect(screen.queryByLabelText(/^Unit cost/)).not.toBeOnTheScreen();
    await press('Save');
    await waitFor(() => expect(requestsTo('post', `${ONE}/lines`)).toHaveLength(1));
    expect(sent('post', `${ONE}/lines`)).not.toHaveProperty('unit_cost');
  });

  it('an edited one may move to another section', async () => {
    const two = quotation(
      {},
      { sections: [section(), section({ id: 'sc-2', position: 2, title: 'Software', lines: [] })] },
    );
    answerSales({ [`get ${ONE}`]: ok(two), [`patch ${ONE}/lines/ln-1`]: ok(two) });
    await startApp('/sales/q-1/lines/ln-1');
    expect(await screen.findByLabelText(/^Description/)).toHaveDisplayValue('Level transmitter');
    await choose(/^Section/, /Software/);
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', `${ONE}/lines/ln-1`)).toHaveLength(1));
    expect(sent('patch', `${ONE}/lines/ln-1`)).toMatchObject({ section_id: 'sc-2', version: 1 });
  });
});
