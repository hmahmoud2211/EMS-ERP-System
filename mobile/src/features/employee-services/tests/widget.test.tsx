import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { router as navigation } from 'expo-router';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { employee, NOW, order, WORKER_GRANTS } from './serviceFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const NOT_FOUND: MockAnswer = { status: 404, data: envelope('not_found') };

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers({ now: NOW });
});
afterEach(settleApp);

const home = (routes: Record<string, MockAnswer | MockHandler>, grants = WORKER_GRANTS) =>
  apiRoutes(routes, { '/me/bootstrap': employee(grants) });
const ORDERS = '/service-orders';

it('Home shows what has waited the longest to whoever does it', async () => {
  answerApi(home({ [`get ${ORDERS}`]: page([order()]), [`get ${ORDERS}/o-1`]: ok(order()) }));
  const router = await startApp('/home');
  const row = await screen.findByRole('button', {
    name: 'Employment letter, REQ-2026-0001 · Dana (synthetic) · Due 18 Dec 2026',
  });
  expect(requestsTo('get', ORDERS)[0]?.params).toMatchObject({
    status: ['open', 'in_progress'],
    limit: 3,
  });
  await fireEvent.press(screen.getByRole('button', { name: 'Employee requests to do' }));
  await waitFor(() => expect(router.getPathname()).toBe('/employee-services/orders'));
  await act(async () => navigation.back());
  await fireEvent.press(row);
  await waitFor(() => expect(router.getPathname()).toBe('/employee-services/orders/o-1'));
});

it('Home says that there is nothing to do', async () => {
  answerApi(home({ [`get ${ORDERS}`]: page([]) }));
  await startApp('/home');
  expect(await screen.findByText('Nothing to do')).toBeOnTheScreen();
});

it('Home asks nothing for whoever only sees them, or while the module is off', async () => {
  const seeing = { 'employee_services.view': 'department' } as typeof WORKER_GRANTS;
  for (const bootstrap of [employee(seeing), employee(WORKER_GRANTS, ['employee_services'])]) {
    answerApi(apiRoutes({}, { '/me/bootstrap': bootstrap, '/me/attendance': NOT_FOUND }));
    await startApp('/home');
    expect(await screen.findByRole('button', { name: 'My profile' })).toBeOnTheScreen();
    expect(requestsTo('get', ORDERS)).toHaveLength(0);
    await settleApp();
    await saveSession(SAVED_SESSION);
  }
});
