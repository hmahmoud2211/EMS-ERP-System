import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { onlineManager } from '@tanstack/react-query';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { sendOrKeep } from '@/offline';
import { saveSession } from '@/storage/sessionStorage';

import { CHECK_LANE, checkPath } from '../utils/checkState';
import { CHECKED_IN, NOW, now, worker } from './attendanceFixtures';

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
afterEach(async () => {
  onlineManager.setOnline(true);
  await settleApp();
});

const home = (routes: Record<string, MockAnswer | MockHandler>, bootstrap = worker()) =>
  apiRoutes(routes, { '/me/bootstrap': bootstrap });

it('Home says whether the user is checked in, and opens attendance', async () => {
  answerApi(home({ 'get /me/attendance': ok(CHECKED_IN) }));
  const router = await startApp('/home');
  expect(await screen.findByText("You're checked in")).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'Attendance' }));
  await waitFor(() => expect(router.getPathname()).toBe('/attendance'));
});

it('Home says it of a check-in that is still on the device', async () => {
  answerApi(home({ 'get /me/attendance': ok(now()) }));
  await startApp('/home');
  expect(await screen.findByText("You're not checked in")).toBeOnTheScreen();
  expect(screen.queryByText('Not sent yet: only on this device')).toBeNull();
  onlineManager.setOnline(false);
  await act(() =>
    sendOrKeep({
      title: 'attendance.check.in',
      lane: CHECK_LANE,
      method: 'POST',
      path: checkPath('in'),
      body: { occurred_at: '2026-12-16T08:30:00Z' },
      refreshes: [],
    }),
  );
  expect(await screen.findByText("You're checked in")).toBeOnTheScreen();
  expect(screen.getByText('Not sent yet: only on this device')).toBeOnTheScreen();
});

it('Home has nothing about the days of somebody who is no employee', async () => {
  answerApi(home({ 'get /me/attendance': NOT_FOUND }));
  await startApp('/home');
  expect(await screen.findByRole('button', { name: 'My profile' })).toBeOnTheScreen();
  await waitFor(() => expect(screen.queryByRole('button', { name: 'Attendance' })).toBeNull());
});

it('Home asks nothing about attendance while the module is off', async () => {
  answerApi(home({}, worker({}, { 'module.attendance': false })));
  await startApp('/home');
  expect(await screen.findByRole('button', { name: 'My profile' })).toBeOnTheScreen();
  expect(screen.queryByRole('button', { name: 'Attendance' })).toBeNull();
  expect(requestsTo('get', '/me/attendance')).toHaveLength(0);
});
