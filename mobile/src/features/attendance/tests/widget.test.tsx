import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { onlineManager } from '@tanstack/react-query';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { sendOrKeep } from '@/offline';
import { saveSession } from '@/storage/sessionStorage';

import { CHECK_LANE, checkPath } from '../utils/checkState';
import {
  BOARD,
  CHECKED_IN,
  days,
  LATE_DAY,
  ME,
  NOW,
  now,
  plannedDay,
  recordedDay,
  worker,
} from './attendanceFixtures';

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

it('Home shows how much of the day is over', async () => {
  answerApi(home({ 'get /me/attendance': ok(CHECKED_IN) }));
  await startApp('/home');
  expect(await screen.findByText('2 h 55 min of 8 h, with breaks')).toBeOnTheScreen();
  expect(screen.getByText('36%', { includeHiddenElements: true })).toBeOnTheScreen();
  // It goes on by itself.
  await act(() => jest.advanceTimersByTime(60_000));
  expect(await screen.findByText('2 h 56 min of 8 h, with breaks')).toBeOnTheScreen();
});

const DAYS = 'get /me/attendance-days';

it('Home charts the hours of the last week, against the week before', async () => {
  const before = recordedDay('2026-12-06', { worked_minutes: 400 });
  const dayOff = plannedDay('2026-12-12', { kind: 'day_off', work: null });
  answerApi(
    home({
      'get /me/attendance': ok(now()),
      [DAYS]: days(ME, before, dayOff, plannedDay('2026-12-14'), LATE_DAY),
    }),
  );
  await startApp('/home');
  // Today isn't over, so it isn't counted.
  expect(await screen.findByText('8 h 10 min')).toBeOnTheScreen();
  expect(requestsTo('get', '/me/attendance-days')[0]?.params).toEqual({
    start_date: '2026-12-02',
    end_date: '2026-12-15',
  });
  expect(screen.getByText('1 h 30 min more than in the 7 days before')).toBeOnTheScreen();
  expect(screen.getByText('The last 7 days, until yesterday')).toBeOnTheScreen();
  expect(screen.getByRole('button', { name: 'Sat, 12 Dec 2026: Day off' })).toBeOnTheScreen();
  expect(screen.getByRole('button', { name: 'Mon, 14 Dec 2026: Not recorded' })).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'Tue, 15 Dec 2026: 8 h 10 min' }));
  expect(screen.getByText('Tue, 15 Dec 2026: 8 h 10 min')).toBeOnTheScreen();
});

it('Home compares with nothing that was never recorded', async () => {
  answerApi(home({ 'get /me/attendance': ok(now()), [DAYS]: days(ME, LATE_DAY) }));
  await startApp('/home');
  expect(await screen.findByText('8 h 10 min')).toBeOnTheScreen();
  expect(screen.queryByText(/7 days before/)).toBeNull();
});

it('Home draws no chart of days with nothing on them', async () => {
  answerApi(home({ 'get /me/attendance': ok(now()), [DAYS]: days(ME) }));
  await startApp('/home');
  expect(await screen.findByText('Nothing was recorded in this time.')).toBeOnTheScreen();
});

describe('the team on Home', () => {
  const manager = worker({ 'attendance.view': 'department' });
  const team = (board: MockAnswer) =>
    home({ 'get /me/attendance': NOT_FOUND, 'get /attendance-board': board }, manager);

  it('counts where everybody stands today, and opens the list', async () => {
    answerApi(team(page(BOARD)));
    const router = await startApp('/home');
    expect(await screen.findByLabelText('At work now: 1')).toBeOnTheScreen();
    expect(screen.getByLabelText('Not checked in yet: 1')).toBeOnTheScreen();
    expect(screen.queryByText('On leave')).toBeNull();
    await fireEvent.press(screen.getByRole('button', { name: 'Team today' }));
    await waitFor(() => expect(router.getPathname()).toBe('/attendance/board'));
  });

  it('doesn’t pass a part of them off as everybody', async () => {
    answerApi(team(page(BOARD, 'cursor-2')));
    await startApp('/home');
    expect(await screen.findByText(/too many people to add up here/)).toBeOnTheScreen();
    expect(screen.queryByLabelText('At work now: 1')).toBeNull();
  });

  it('is asked for only by whoever may see it', async () => {
    answerApi(home({ 'get /me/attendance': ok(now()) }));
    await startApp('/home');
    expect(await screen.findByText("You're not checked in")).toBeOnTheScreen();
    expect(requestsTo('get', '/attendance-board')).toHaveLength(0);
  });
});
