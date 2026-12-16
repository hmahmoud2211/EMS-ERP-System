import { onlineManager } from '@tanstack/react-query';
import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import * as Location from 'expo-location';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Linking } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import {
  CHECKED_IN,
  now,
  NOW,
  plannedDay,
  syntheticStay,
  worker,
  YESTERDAY,
} from './attendanceFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const IN = '/me/attendance/actions/check-in';
const OUT = '/me/attendance/actions/check-out';
// The test's clock runs on a little as it waits.
const AT_ELEVEN = expect.stringMatching(/^2026-12-16T09:00:0/) as string;
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const sent = (url: string) =>
  requestsTo('post', url).map(({ data }) => JSON.parse(String(data)) as Record<string, unknown>);
const button = (name: string) => screen.findByRole('button', { name });
const press = async (name: string) => fireEvent.press(await button(name));
const asksLocation = Location.requestForegroundPermissionsAsync as jest.Mock;
const readsLocation = Location.getCurrentPositionAsync as jest.Mock;

/** The API as it stands: what `GET /me/attendance` answers changes once something is sent. */
function attendanceApi(
  before: ReturnType<typeof now>,
  after: ReturnType<typeof now>,
  routes: Record<string, MockAnswer | MockHandler> = {},
) {
  let current = before;
  const changed = (): MockAnswer => {
    current = after;
    return ok(after);
  };
  return apiRoutes(
    {
      'get /me/attendance': () => ok(current),
      [`post ${IN}`]: changed,
      [`post ${OUT}`]: changed,
      ...routes,
    },
    { '/me/bootstrap': worker() },
  );
}

beforeEach(async () => {
  await resetApp();
  onlineManager.setOnline(true);
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers({ now: NOW });
});

afterEach(async () => {
  onlineManager.setOnline(true);
  await settleApp();
  jest.restoreAllMocks();
});

describe('checking in and out', () => {
  it('opens from Work, and checks in at the phone’s own time', async () => {
    answerApi(attendanceApi(now(), CHECKED_IN));
    const router = await startApp('/work');
    await press('Attendance');
    await waitFor(() => expect(router.getPathname()).toBe('/attendance'));
    expect(await screen.findByText("You're not checked in")).toBeOnTheScreen();
    expect(screen.getByText('Today: 08:00 – 16:00 · Day shift (synthetic)')).toBeOnTheScreen();
    // The location isn't asked for, so nothing says that it is.
    expect(screen.queryByText(/compares where you are/)).toBeNull();

    await press('Check in');
    expect(await screen.findByText("You're checked in")).toBeOnTheScreen();
    expect(screen.getByText('Since 08:05 · Office')).toBeOnTheScreen();
    expect(sent(IN)).toEqual([{ occurred_at: AT_ELEVEN }]);
    expect(requestsTo('post', IN)[0]?.headers?.['Idempotency-Key']).toBeTruthy();
    expect(asksLocation).not.toHaveBeenCalled();
    expect(screen.queryByRole('button', { name: 'Check in' })).toBeNull();
  });

  it('checks out, and can be checked in again', async () => {
    answerApi(attendanceApi(CHECKED_IN, now()));
    await startApp('/attendance');
    await press('Check out');
    expect(await screen.findByText("You're not checked in")).toBeOnTheScreen();
    expect(sent(OUT)).toEqual([{ occurred_at: AT_ELEVEN }]);
    expect(await button('Check in')).toBeOnTheScreen();
  });

  it('can be done from somewhere else than planned', async () => {
    answerApi(attendanceApi(now(), CHECKED_IN));
    await startApp('/attendance');
    await press('Check in from somewhere else');
    // The plan says the office, so that isn't somewhere else.
    expect(screen.queryByRole('button', { name: 'Office' })).toBeNull();
    await press('Site');
    await waitFor(() => expect(sent(IN)).toHaveLength(1));
    expect(sent(IN)[0]).toEqual({ occurred_at: AT_ELEVEN, work_mode: 'site' });
  });

  it('says so when the server refuses, and keeps nothing to send again', async () => {
    const refused = {
      status: 409,
      data: envelope('attendance.already_checked_in', 'You are already checked in.'),
    };
    answerApi(attendanceApi(now(), now(), { [`post ${IN}`]: refused }));
    await startApp('/attendance');
    await press('Check in');
    expect(await screen.findByText('You are already checked in.')).toBeOnTheScreen();
    expect(screen.queryByText(/Not sent yet/)).toBeNull();
    expect(screen.getByText("You're not checked in")).toBeOnTheScreen();
  });

  it('explains a phone whose clock is ahead', async () => {
    const ahead = {
      status: 422,
      data: envelope('validation_error', 'Check the fields.', [
        { field: 'occurred_at', code: 'out_of_range', message: 'Out of range.', params: {} },
      ]),
    };
    answerApi(attendanceApi(now(), now(), { [`post ${IN}`]: ahead }));
    await startApp('/attendance');
    await press('Check in');
    expect(await screen.findByText(/This phone's clock is ahead/)).toBeOnTheScreen();
  });
});

describe('without a network', () => {
  it('keeps the check-in, shows it, and sends it as it happened', async () => {
    answerApi(attendanceApi(now(), CHECKED_IN));
    await startApp('/attendance');
    await button('Check in');
    await act(async () => onlineManager.setOnline(false));
    await press('Check in');
    expect(await screen.findByText("You're checked in")).toBeOnTheScreen();
    expect(screen.getByText('Not sent yet: only on this device')).toBeOnTheScreen();
    expect(screen.getByText('Since 11:00')).toBeOnTheScreen();
    expect(sent(IN)).toHaveLength(0);

    // They leave before there is a network again: the day is sent in its order.
    jest.setSystemTime(new Date('2026-12-16T13:00:00Z'));
    await press('Check out');
    expect(await screen.findByText('Checked out at 15:00')).toBeOnTheScreen();
    expect(await button('Check in')).toBeOnTheScreen();
    answerApi(attendanceApi(now(), now()));
    await act(async () => onlineManager.setOnline(true));
    await waitFor(() => expect(sent(OUT)).toHaveLength(1));
    expect(sent(IN)).toEqual([{ occurred_at: AT_ELEVEN }]);
    expect(sent(OUT)).toEqual([{ occurred_at: expect.stringMatching(/^2026-12-16T13:00:/) }]);
    await waitFor(() => expect(screen.queryByText(/Not sent yet/)).toBeNull());
  });

  it('shows what the server made of it once it was sent', async () => {
    let arrive = () => {};
    const arrived = new Promise<void>((resolve) => (arrive = resolve));
    let current = now();
    const taken = async (): Promise<MockAnswer> => {
      await arrived;
      current = CHECKED_IN;
      return ok(CHECKED_IN);
    };
    const routes = { 'get /me/attendance': () => ok(current), [`post ${IN}`]: taken };
    answerApi(attendanceApi(now(), now(), routes));
    await startApp('/attendance');
    await button('Check in');
    await act(async () => onlineManager.setOnline(false));
    await press('Check in');
    expect(await screen.findByText('Since 11:00')).toBeOnTheScreen();
    await act(async () => onlineManager.setOnline(true));
    await waitFor(() => expect(sent(IN)).toHaveLength(1));
    // Being online again asks for the day by itself, before the server has the check-in.
    await act(async () => jest.advanceTimersByTimeAsync(100));
    await act(async () => arrive());
    expect(await screen.findByText('Since 08:05 · Office')).toBeOnTheScreen();
    expect(screen.queryByText(/Not sent yet/)).toBeNull();
  });
});

describe('the location', () => {
  const withLocation = (check: 'asked' | 'required', before = now()) =>
    attendanceApi({ ...before, location_check: check }, { ...CHECKED_IN, location_check: check });

  it('is announced, and read once as they check in', async () => {
    answerApi(withLocation('asked'));
    await startApp('/attendance');
    expect(await screen.findByText(/compares where you are/)).toBeOnTheScreen();
    expect(readsLocation).not.toHaveBeenCalled();
    await press('Check in');
    await waitFor(() => expect(sent(IN)).toHaveLength(1));
    expect(sent(IN)[0]).toEqual({
      occurred_at: AT_ELEVEN,
      position: { latitude: 30.1, longitude: 31.2, accuracy_meters: 12 },
    });
    expect(readsLocation).toHaveBeenCalledTimes(1);
  });

  it('isn’t needed where it is only asked for', async () => {
    asksLocation.mockResolvedValueOnce({ granted: false });
    answerApi(withLocation('asked'));
    await startApp('/attendance');
    await press('Check in');
    await waitFor(() => expect(sent(IN)).toEqual([{ occurred_at: AT_ELEVEN }]));
  });

  it('is needed to check in where the organization says so', async () => {
    asksLocation.mockResolvedValueOnce({ granted: false });
    const open = jest.spyOn(Linking, 'openSettings').mockResolvedValue();
    answerApi(withLocation('required'));
    await startApp('/attendance');
    await press('Check in');
    expect(await screen.findByText(/Checking in here needs your location/)).toBeOnTheScreen();
    expect(sent(IN)).toHaveLength(0);
    await press('Open settings');
    expect(open).toHaveBeenCalledTimes(1);
  });

  it('never keeps anybody from checking out', async () => {
    asksLocation.mockResolvedValueOnce({ granted: false });
    answerApi(withLocation('required', CHECKED_IN));
    await startApp('/attendance');
    await press('Check out');
    await waitFor(() => expect(sent(OUT)).toEqual([{ occurred_at: AT_ELEVEN }]));
  });
});

describe('a day left open', () => {
  it('offers to start today anew', async () => {
    const forgotten = now({
      day: plannedDay(YESTERDAY),
      open_stay: syntheticStay(`${YESTERDAY}T06:00:00Z`, null),
      can_check_in: false,
    });
    answerApi(attendanceApi(forgotten, CHECKED_IN));
    await startApp('/attendance');
    expect(await screen.findByText(/still checked in from a day before/)).toBeOnTheScreen();
    expect(screen.getByText('Since 15 Dec 2026, 08:00 · Office')).toBeOnTheScreen();
    await press('Check in for today');
    await waitFor(() => expect(sent(IN)).toHaveLength(1));
  });
});

describe('somebody who is no employee', () => {
  it('has nothing to check in to', async () => {
    answerApi(
      apiRoutes(
        { 'get /me/attendance': { status: 404, data: envelope('not_found') } },
        { '/me/bootstrap': worker() },
      ),
    );
    await startApp('/attendance');
    expect(await screen.findByText('No attendance of your own')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Check in' })).toBeNull();
  });
});
