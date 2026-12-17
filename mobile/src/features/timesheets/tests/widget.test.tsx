import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { answerApi } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { entry, MONDAY, NOW, ownWeek, sheet, TODAY, worker } from './timesheetFixtures';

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

const home = (routes: Record<string, MockAnswer | MockHandler>, bootstrap = worker()) =>
  apiRoutes(routes, { '/me/bootstrap': bootstrap });
const THIS_WEEK = `get /me/timesheet-weeks/${TODAY}`;

it('Home adds up one’s own week, and opens the timesheets', async () => {
  const entries = [entry({ minutes: 480 }), entry({ work_date: MONDAY, minutes: 90 })];
  answerApi(home({ [THIS_WEEK]: ok(ownWeek(sheet({ entries, status: 'returned' }))) }));
  const router = await startApp('/home');
  expect(await screen.findByText('9 h 30 min in all')).toBeOnTheScreen();
  expect(screen.getByText('13 Dec 2026 – 19 Dec 2026')).toBeOnTheScreen();
  expect(screen.getByLabelText('Status: Returned for changes')).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'My week' }));
  await waitFor(() => expect(router.getPathname()).toBe('/timesheets'));
});

it('Home shows a week with nothing in it yet', async () => {
  answerApi(home({ [THIS_WEEK]: ok(ownWeek()) }));
  await startApp('/home');
  expect(await screen.findByText('0 min in all')).toBeOnTheScreen();
  expect(screen.queryByLabelText(/^Status: (Draft|Returned)/)).toBeNull();
});

it('Home has no week of somebody who is no employee', async () => {
  answerApi(home({ [THIS_WEEK]: NOT_FOUND }));
  await startApp('/home');
  expect(await screen.findByRole('button', { name: 'My profile' })).toBeOnTheScreen();
  await waitFor(() => expect(screen.queryByRole('button', { name: 'My week' })).toBeNull());
});
