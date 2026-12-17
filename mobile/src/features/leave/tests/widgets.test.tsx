import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { account, MANAGER_GRANTS, NOW, SARA, worker } from './leaveFixtures';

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

const away = (id: string, overrides: object = {}) => ({
  id,
  employee: { ...SARA, id: `e-${id}`, full_name_en: `Person ${id} (synthetic)` },
  starts_on: '2026-12-15',
  ends_on: '2026-12-17',
  starts_midday: false,
  ends_midday: false,
  status: 'approved',
  ...overrides,
});
const home = (routes: Record<string, MockAnswer | MockHandler>, grants = {}) =>
  apiRoutes(
    { 'get /me/leave-balances': ok(account()), 'get /leave-calendar': page([]), ...routes },
    { '/me/bootstrap': worker(grants) },
  );

it('Home shows what is left of one’s own leave, and opens it', async () => {
  answerApi(home({}));
  const router = await startApp('/home');
  expect(await screen.findByText('18.5 days')).toBeOnTheScreen();
  expect(screen.getByText(/^Left of /)).toBeOnTheScreen();
  // What isn't counted has no balance to show.
  expect(screen.queryByText("No balance: it isn't counted")).toBeNull();
  // Who is away is for those who may see the calendar.
  expect(screen.queryByRole('button', { name: 'Away today' })).toBeNull();
  expect(requestsTo('get', '/leave-calendar')).toHaveLength(0);
  await fireEvent.press(screen.getByRole('button', { name: 'My leave' }));
  await waitFor(() => expect(router.getPathname()).toBe('/leave'));
});

it('Home says so when there is no leave to count', async () => {
  answerApi(home({ 'get /me/leave-balances': ok({ ...account(), balances: [] }) }));
  await startApp('/home');
  expect(await screen.findByText('There is no leave you can ask for yet')).toBeOnTheScreen();
});

it('Home tells a manager who is away today, and no more than a few', async () => {
  const people = ['1', '2', '3', '4', '5', '6', '7'].map((id) => away(id));
  const undecided = away('8', { status: 'in_review' });
  answerApi(
    home(
      { 'get /me/leave-balances': NOT_FOUND, 'get /leave-calendar': page([undecided, ...people]) },
      MANAGER_GRANTS,
    ),
  );
  const router = await startApp('/home');
  expect(await screen.findByText('Person 1 (synthetic)')).toBeOnTheScreen();
  expect(requestsTo('get', '/leave-calendar')[0]?.params).toMatchObject({
    start_date: '2026-12-16',
    end_date: '2026-12-16',
  });
  expect(screen.getByText('Person 5 (synthetic)')).toBeOnTheScreen();
  expect(screen.queryByText('Person 6 (synthetic)')).toBeNull();
  expect(screen.getByText('And 2 more')).toBeOnTheScreen();
  // Nobody is away before it is approved.
  expect(screen.queryByText('Person 8 (synthetic)')).toBeNull();
  // They are no employee: nothing of their own.
  await waitFor(() => expect(screen.queryByRole('button', { name: 'My leave' })).toBeNull());
  await fireEvent.press(screen.getByRole('button', { name: 'Away today' }));
  await waitFor(() => expect(router.getPathname()).toBe('/leave/calendar'));
});

it('Home says that nobody is away', async () => {
  answerApi(home({ 'get /leave-calendar': page([away('1')].slice(1)) }, MANAGER_GRANTS));
  await startApp('/home');
  expect(await screen.findByText('Nobody is away today.')).toBeOnTheScreen();
  expect(screen.queryByText(/^And/)).toBeNull();
});
