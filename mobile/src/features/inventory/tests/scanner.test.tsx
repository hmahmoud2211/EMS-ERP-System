import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import {
  ALLOWED,
  BLOCKED,
  camera,
  NOT_ASKED,
  REFUSED,
  scan,
  setCamera,
  timesAsked,
} from '@tests/utils/fakeCamera';
import { requestsTo } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { AppState, Linking } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import { answerInventory, asked, press, type } from './inventoryApp';
import { BARCODE, ok, product, READER } from './inventoryFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers();
  setCamera();
});
afterEach(async () => {
  await settleApp();
  jest.restoreAllMocks();
});

const SCAN = '/inventory/scan';
const LOOKUP = '/products/by-barcode';
const FOUND = { [`get ${LOOKUP}`]: ok(product()) };
const MISSING = { [`get ${LOOKUP}`]: { status: 404, data: envelope('not_found', 'Not found.') } };

describe('scanning a product', () => {
  it('opens the one found, and is ready for the next', async () => {
    answerInventory(FOUND);
    const router = await startApp(SCAN);
    await scan(` ${BARCODE}`);
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/products/p-1'));
    expect(asked(LOOKUP)).toEqual({ code: BARCODE });
    await press('Go back');
    await waitFor(() => expect(router.getPathname()).toBe(SCAN));
    await waitFor(() => expect(camera()).toBeOnTheScreen());
    // The same item again, whose answer is still known.
    await scan(BARCODE);
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/products/p-1'));
  });

  it('offers to add the one that is missing, with its barcode', async () => {
    answerInventory(MISSING);
    const router = await startApp(SCAN);
    await scan('999');
    expect(await screen.findByText('No product has this barcode')).toBeOnTheScreen();
    expect(camera()).toBeNull();
    await press('Add a product with it');
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/products/new'));
    expect((await screen.findByLabelText(/^Barcode/)).props.value).toBe('999');
  });

  it('offers it to nobody who may not add products', async () => {
    answerInventory(MISSING, READER);
    await startApp(SCAN);
    await scan('999');
    await screen.findByText('No product has this barcode');
    expect(screen.queryByRole('button', { name: 'Add a product with it' })).toBeNull();
    await press('Scan another');
    await waitFor(() => expect(camera()).toBeOnTheScreen());
  });

  it('says what went wrong, and tries again', async () => {
    answerInventory({
      [`get ${LOOKUP}`]: { status: 403, data: envelope('permission_denied', 'Not allowed.') },
    });
    await startApp(SCAN);
    await scan(BARCODE);
    expect(await screen.findByText('Not allowed.')).toBeOnTheScreen();
    expect(screen.queryByText('No product has this barcode')).toBeNull();
  });

  it('does not look for what no barcode holds', async () => {
    answerInventory(FOUND);
    await startApp(SCAN);
    await scan('باركود');
    expect(await screen.findByText(/can't hold what this code says/)).toBeOnTheScreen();
    expect(requestsTo('get', LOOKUP)).toHaveLength(0);
  });

  it('takes a barcode that is typed', async () => {
    answerInventory(FOUND);
    const router = await startApp(SCAN);
    await press('Find');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await type(/^Or type the barcode/, BARCODE);
    await press('Find');
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/products/p-1'));
  });

  it('is closed to whoever may not see the catalogue', async () => {
    setCamera(NOT_ASKED, ALLOWED);
    answerInventory({}, {});
    await startApp(SCAN);
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(timesAsked()).toBe(0);
  });
});

describe('the camera', () => {
  it('is asked for once, as the scanner opens', async () => {
    setCamera(NOT_ASKED, ALLOWED);
    answerInventory();
    await startApp(SCAN);
    await waitFor(() => expect(camera()).toBeOnTheScreen());
    expect(timesAsked()).toBe(1);
  });

  it('refused, is asked for again only by the user, and typing still works', async () => {
    setCamera(NOT_ASKED, REFUSED);
    answerInventory();
    await startApp(SCAN);
    expect(await screen.findByText('The camera is off for this app')).toBeOnTheScreen();
    expect(screen.getByLabelText(/^Or type the barcode/)).toBeOnTheScreen();
    expect(timesAsked()).toBe(1);
    await press('Allow the camera');
    expect(timesAsked()).toBe(2);
  });

  it('blocked, is allowed in the settings, and works on coming back', async () => {
    const settings = jest.spyOn(Linking, 'openSettings').mockResolvedValue();
    const listen = jest.spyOn(AppState, 'addEventListener');
    setCamera(BLOCKED);
    answerInventory();
    await startApp(SCAN);
    await press('Open settings');
    expect(settings).toHaveBeenCalled();
    setCamera(ALLOWED);
    await act(() => {
      for (const [event, listener] of listen.mock.calls) if (event === 'change') listener('active');
    });
    await waitFor(() => expect(camera()).toBeOnTheScreen());
  });

  it('that does not start says so', async () => {
    answerInventory();
    await startApp(SCAN);
    await waitFor(() => expect(camera()).toBeOnTheScreen());
    await fireEvent(camera()!, 'mountError', { message: 'no camera' });
    expect(await screen.findByText("The camera doesn't work")).toBeOnTheScreen();
  });

  it('has a light', async () => {
    answerInventory();
    await startApp(SCAN);
    await press('Turn the light on');
    expect(camera()?.props.enableTorch).toBe(true);
    await press('Turn the light off');
    expect(camera()?.props.enableTorch).toBe(false);
  });

  it('reads a barcode into the form', async () => {
    answerInventory();
    await startApp('/inventory/products/p-1/edit');
    await press('Scan the barcode');
    await scan('4006381333931');
    await waitFor(() => expect(camera()).toBeNull());
    expect(screen.getByLabelText(/^Barcode/).props.value).toBe('4006381333931');
  });
});
