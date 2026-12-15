import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { pickDate } from '@tests/utils/datePicker';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import type { MockAnswer, MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert, type AlertButton } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import type { HolidayRead, WorkCalendarRead } from '../api/workCalendarsApi';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;
const AT = '2026-12-01T09:00:00Z';
const clock = (hours: number) => new Date(2026, 11, 13, hours, 0);

// A synthetic week (Rule §25), not a claim about anyone's working hours.
const OFFICE: WorkCalendarRead = {
  id: 'wc-1',
  name_en: 'Head office (synthetic)',
  name_ar: null,
  timezone: null,
  is_default: true,
  days: [7, 1, 2, 3, 4].map((weekday) => ({
    weekday,
    start_time: '08:00',
    end_time: '16:00',
  })),
  branches: [],
  version: 3,
  created_at: AT,
  updated_at: AT,
};
const SITE: WorkCalendarRead = {
  ...OFFICE,
  id: 'wc-2',
  name_en: 'Site (synthetic)',
  timezone: 'Asia/Riyadh',
  is_default: false,
  branches: [{ id: 'b-1', code: 'RUH', name_en: 'Riyadh (synthetic)', name_ar: null }],
};
const HOLIDAY: HolidayRead = {
  id: 'h-1',
  name_en: 'Founding Day (synthetic)',
  name_ar: null,
  starts_on: '2027-01-07',
  ends_on: '2027-01-08',
  is_half_day: false,
  version: 4,
  created_at: AT,
  updated_at: AT,
};
const HOLIDAYS = '/work-calendars/wc-2/holidays';

const GRANTS = {
  'calendar.view': 'organization',
  'calendar.work_calendars.manage': 'organization',
  'calendar.holidays.manage': 'organization',
};

function calendarsApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  grants: Record<string, string> = GRANTS,
) {
  return apiRoutes(
    {
      'get /work-calendars': page([OFFICE, SITE]),
      'get /work-calendars/wc-1': ok(OFFICE),
      'get /work-calendars/wc-2': ok(SITE),
      'get /work-calendars/wc-1/holidays': page([]),
      [`get ${HOLIDAYS}`]: page([HOLIDAY]),
      ...routes,
    },
    {
      '/me/bootstrap': adminBootstrap({ ...grants, 'settings.view': 'organization' }, [
        'calendar',
        'settings',
      ]),
    },
  );
}

function confirmWith(label: string) {
  jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons?: AlertButton[]) => {
    buttons?.find((button) => button.text === label)?.onPress?.();
  });
}

describe('work calendars', () => {
  it('open from the settings, and show their week and holidays', async () => {
    answerApi(calendarsApi());
    const router = await startApp('/admin/settings');
    await fireEvent.press(await screen.findByRole('button', { name: 'Work calendars' }));
    await fireEvent.press(
      await screen.findByRole('button', {
        name: 'Head office (synthetic), Default calendar · Working days a week: 5',
      }),
    );
    await waitFor(() => expect(router.getPathname()).toBe('/admin/calendars/wc-1'));
    expect(await screen.findAllByText('08:00 – 16:00')).toHaveLength(5);
    // Friday and Saturday.
    expect(screen.getAllByText('Day off')).toHaveLength(2);
    expect(await screen.findByText('No holidays yet')).toBeOnTheScreen();
    // The default one must be replaced before it can go.
    expect(screen.getByRole('button', { name: 'Edit' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Delete' })).toBeNull();
  });

  it('are made the default, or deleted, once confirmed', async () => {
    const url = '/work-calendars/wc-2/actions/make-default';
    answerApi(
      calendarsApi({
        [`post ${url}`]: ok({ ...SITE, is_default: true }),
        'delete /work-calendars/wc-2': { status: 204 },
      }),
    );
    const router = await startApp('/admin/calendars/wc-2');
    confirmWith('Make it the default');
    await fireEvent.press(await screen.findByRole('button', { name: 'Make it the default' }));
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({ version: 3 });

    confirmWith('Delete');
    await fireEvent.press(screen.getByRole('button', { name: 'Delete' }));
    await waitFor(() => expect(requestsTo('delete', '/work-calendars/wc-2')).toHaveLength(1));
    expect(router.getPathname()).not.toBe('/admin/calendars/wc-2/edit');
  });

  it('start with no day worked, and each day takes the hours of the one before', async () => {
    const created = { ...SITE, id: 'wc-1' };
    answerApi(calendarsApi({ 'post /work-calendars': { status: 201, data: created } }));
    const router = await startApp('/admin/calendars/new');
    await fireEvent.changeText(await screen.findByLabelText('Name in English'), 'Workshop');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('Switch on at least one working day.')).toBeOnTheScreen();

    await fireEvent(screen.getByRole('switch', { name: 'Sunday' }), 'valueChange', true);
    await pickDate('Sunday: from, required: Not chosen', clock(9));
    await pickDate('Sunday: to, required: Not chosen', clock(17));
    await fireEvent(screen.getByRole('switch', { name: 'Monday' }), 'valueChange', true);
    expect(screen.getByRole('button', { name: 'Monday: to, required: 17:00' })).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    await waitFor(() => expect(router.getPathname()).toBe('/admin/calendars/wc-1'));
    expect(sent('post', '/work-calendars')).toEqual({
      name_en: 'Workshop',
      name_ar: null,
      timezone: null,
      days: [
        { weekday: 7, start_time: '09:00', end_time: '17:00' },
        { weekday: 1, start_time: '09:00', end_time: '17:00' },
      ],
      branch_ids: [],
    });
  });

  it('keep their branches and hours when only the name changes', async () => {
    answerApi(calendarsApi({ 'patch /work-calendars/wc-2': ok(SITE) }));
    await startApp('/admin/calendars/wc-2/edit');
    await fireEvent.changeText(await screen.findByDisplayValue('Site (synthetic)'), 'Sites');
    expect(screen.getByRole('button', { name: 'Branches: Riyadh (synthetic)' })).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    await waitFor(() => expect(requestsTo('patch', '/work-calendars/wc-2')).toHaveLength(1));
    expect(sent('patch', '/work-calendars/wc-2')).toMatchObject({
      version: 3,
      name_en: 'Sites',
      timezone: 'Asia/Riyadh',
      branch_ids: ['b-1'],
      days: OFFICE.days,
    });
  });
});

describe('holidays', () => {
  const ROW = 'Founding Day (synthetic), 7 Jan 2027 – 8 Jan 2027';

  it('are added to their calendar, for one day unless an end is given', async () => {
    answerApi(calendarsApi({ [`post ${HOLIDAYS}`]: { status: 201, data: HOLIDAY } }));
    await startApp('/admin/calendars/wc-2');
    await fireEvent.press(await screen.findByRole('button', { name: 'New holiday' }));
    await fireEvent.changeText(await screen.findByLabelText('Name in English'), 'New Year');
    await pickDate('First day, required: Not chosen', new Date(2027, 0, 1, 12));
    await fireEvent(screen.getByRole('switch', { name: 'Half a day' }), 'valueChange', true);
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    await waitFor(() => expect(requestsTo('post', HOLIDAYS)).toHaveLength(1));
    expect(sent('post', HOLIDAYS)).toEqual({
      name_en: 'New Year',
      name_ar: null,
      starts_on: '2027-01-01',
      ends_on: '2027-01-01',
      is_half_day: true,
    });
  });

  it('are changed and deleted by whoever looks after them, without the calendar’s grant', async () => {
    confirmWith('Delete');
    answerApi(
      calendarsApi(
        { [`patch ${HOLIDAYS}/h-1`]: ok(HOLIDAY), [`delete ${HOLIDAYS}/h-1`]: { status: 204 } },
        { 'calendar.view': 'organization', 'calendar.holidays.manage': 'organization' },
      ),
    );
    const router = await startApp('/admin/calendars/wc-2');
    await fireEvent.press(await screen.findByRole('button', { name: ROW }));
    expect(screen.queryByRole('button', { name: 'Edit' })).toBeNull();
    await waitFor(() => expect(router.getPathname()).toBe('/admin/calendars/wc-2/holidays/h-1'));
    // Half a day is only for a single day, and this one runs for two.
    await fireEvent(await screen.findByRole('switch', { name: 'Half a day' }), 'valueChange', true);
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('Half a day is only for a single day.')).toBeOnTheScreen();
    expect(requestsTo('patch', `${HOLIDAYS}/h-1`)).toHaveLength(0);

    await fireEvent.press(screen.getByRole('button', { name: 'Delete' }));
    await waitFor(() => expect(requestsTo('delete', `${HOLIDAYS}/h-1`)).toHaveLength(1));
    await waitFor(() => expect(router.getPathname()).toBe('/admin/calendars/wc-2'));
  });

  it('are only read by everyone else', async () => {
    answerApi(calendarsApi({}, { 'calendar.view': 'organization' }));
    await startApp('/admin/calendars/wc-2');
    expect(await screen.findByText('Founding Day (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: ROW })).toBeNull();
    expect(screen.queryByRole('button', { name: 'New holiday' })).toBeNull();
  });
});
