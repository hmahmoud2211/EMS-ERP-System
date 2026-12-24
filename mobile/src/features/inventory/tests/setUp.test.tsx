import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { requestsTo } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { categoryBranch } from '../utils/categoryBranch';
import { answerInventory, button, choose, mark, press, sent, type } from './inventoryApp';
import { added, MAKER, METRE, ok, PIECE, PRESSURE, READER, SENSORS } from './inventoryFixtures';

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

describe('the module', () => {
  it('has the catalogue and the scanner, and the set-up for whoever manages it', async () => {
    answerInventory();
    const router = await startApp('/inventory');
    await button('Product categories');
    await button('Scan a product');
    await press('Products');
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/products'));
  });

  it('has no set-up for who only reads', async () => {
    answerInventory({}, READER);
    await startApp('/inventory');
    await button('Products');
    expect(screen.queryByRole('button', { name: 'Units of measure' })).toBeNull();
  });

  it.each(['categories', 'manufacturers', 'units'])('closes the %s to them', async (list) => {
    answerInventory({}, READER);
    await startApp(`/inventory/${list}`);
    expect(await screen.findByText('No access')).toBeOnTheScreen();
  });
});

describe('the categories', () => {
  it('are an outline that opens each', async () => {
    answerInventory();
    const router = await startApp('/inventory/categories');
    await button(/^Control panels.*Inactive/);
    await press("Hide what's under Sensors");
    await waitFor(() =>
      expect(screen.queryByRole('button', { name: /^Pressure transmitters/ })).toBeNull(),
    );
    await press("Show what's under Sensors");
    await press(/^Pressure transmitters/);
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/categories/c-pressure'));
    expect(await button(/^Under.*Sensors/)).toBeOnTheScreen();
  });

  it('take a new one, under another', async () => {
    answerInventory({ 'post /product-categories': added(PRESSURE) });
    await startApp('/inventory/categories/new');
    await type(/^Code/, 'LEVEL');
    await type(/^Name in English/, 'Level meters');
    await choose(/^Under/, /^Sensors/);
    await press('Save');
    await waitFor(() => expect(requestsTo('post', '/product-categories')).toHaveLength(1));
    expect(sent('post', '/product-categories')).toEqual({
      code: 'LEVEL',
      name_en: 'Level meters',
      name_ar: null,
      parent_id: SENSORS.id,
    });
  });

  it('say why one in use cannot be deleted', async () => {
    confirmWith('Delete');
    const refusal = { status: 409, data: envelope('record_in_use', 'Products are in it.') };
    answerInventory({ 'delete /product-categories/c-sensor': refusal });
    await startApp('/inventory/categories/c-sensor');
    await press('Delete');
    expect(await screen.findByText('Products are in it.')).toBeOnTheScreen();
  });

  it('count everything under one as in it', () => {
    const deep = { id: 'c-deep', parent_id: PRESSURE.id };
    expect(categoryBranch([deep, PRESSURE, SENSORS], SENSORS.id)).toEqual([
      SENSORS.id,
      PRESSURE.id,
      'c-deep',
    ]);
    expect(categoryBranch([SENSORS, PRESSURE], PRESSURE.id)).toEqual([PRESSURE.id]);
  });
});

describe('the manufacturers', () => {
  it('are listed, and one is changed', async () => {
    answerInventory({ 'patch /manufacturers/m-1': ok(MAKER) });
    await startApp('/inventory/manufacturers');
    await press(/^Synthetic Instruments/);
    await type(/^Website/, 'not a website');
    await press('Save');
    expect(
      await screen.findByText('Enter a web address, such as https://example.com.'),
    ).toBeOnTheScreen();
    await type(/^Website/, '');
    await type(/^Country/, 'de');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', '/manufacturers/m-1')).toHaveLength(1));
    expect(sent('patch', '/manufacturers/m-1')).toMatchObject({
      country_code: 'DE',
      website: null,
      version: 1,
    });
  });
});

describe('the units', () => {
  it('say how finely each is counted', async () => {
    answerInventory({ 'post /units-of-measure': added(PIECE) });
    await startApp('/inventory/units');
    expect(await button(/^Metre.*Decimal places: 2/)).toBeOnTheScreen();
    expect(await button(/^Piece.*Whole ones only/)).toBeOnTheScreen();
    await press('New unit');
    await type(/^Code/, 'G');
    await type(/^Name in English/, 'Gram');
    await mark('Decimal places: 3');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', '/units-of-measure')).toHaveLength(1));
    expect(sent('post', '/units-of-measure')).toMatchObject({ code: 'G', decimal_places: 3 });
  });

  it('keep their decimal places', async () => {
    answerInventory({ 'patch /units-of-measure/u-metre': ok(METRE) });
    await startApp('/inventory/units/u-metre');
    expect(await screen.findByRole('radio', { name: 'Decimal places: 2' })).toBeDisabled();
    await type(/^Name in English/, 'Meter');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', '/units-of-measure/u-metre')).toHaveLength(1));
    expect(sent('patch', '/units-of-measure/u-metre')).toEqual({
      code: 'M',
      name_en: 'Meter',
      name_ar: 'متر',
      version: 1,
    });
  });
});
