import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { pickDate } from '@tests/utils/datePicker';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import {
  calendarDays,
  DANA,
  listed,
  ME,
  NOW,
  OMAR,
  planner,
  REVIEW,
  SITE_VISIT,
  syntheticEvent,
} from './calendarFixtures';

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
const ONE = '/calendar-events/ev-1';
const REVIEW_1 = { ...REVIEW, id: 'ev-1' };

function calendarApi(routes: Record<string, MockAnswer | MockHandler> = {}, bootstrap = planner()) {
  return apiRoutes(
    {
      'get /calendar-events': page([listed(SITE_VISIT), listed(REVIEW_1)]),
      'get /calendar-days': ok(calendarDays()),
      [`get ${ONE}`]: ok(REVIEW_1),
      ...routes,
    },
    { '/me/bootstrap': bootstrap },
  );
}

/** Opens a page of the app on the fixtures' day: the app starts elsewhere, so its clock is set. */
async function openOn(title: 'Calendar', now = NOW) {
  const router = await startApp('/more');
  await screen.findByRole('button', { name: title });
  jest.setSystemTime(now);
  await fireEvent.press(screen.getByRole('button', { name: title }));
  return router;
}

describe('the calendar', () => {
  it('shows a month, and the events of the day chosen in it', async () => {
    answerApi(calendarApi());
    const router = await openOn('Calendar');
    expect(await screen.findByRole('header', { name: 'December 2026' })).toBeOnTheScreen();
    expect(screen.getByRole('header', { name: '10 December 2026' })).toBeOnTheScreen();
    expect(await screen.findByText('Nothing planned')).toBeOnTheScreen();
    expect(requestsTo('get', '/calendar-events')[0]?.params).toMatchObject({
      ends_at__gte: '2026-11-27T22:00:00.000Z',
      starts_at__lt: '2027-01-03T22:00:00.000Z',
    });

    const busy = await screen.findByRole('button', { name: '13 December 2026, Events: 2' });
    await fireEvent.press(busy);
    const days = '13 Dec 2026 – 14 Dec 2026';
    expect(
      screen.getByRole('button', { name: `Site visit (synthetic), ${days}` }),
    ).toBeOnTheScreen();
    await fireEvent.press(
      screen.getByRole('button', {
        name: 'Design review (synthetic), 14:00 – 15:30 · Room 2, Answer needed',
      }),
    );
    await waitFor(() => expect(router.getPathname()).toBe('/calendar/ev-1'));
  });

  it('marks holidays and days off, in words as well', async () => {
    answerApi(calendarApi());
    await openOn('Calendar');
    expect(
      await screen.findByRole('button', { name: '11 December 2026, Day off' }),
    ).toBeOnTheScreen();
    await fireEvent.press(
      screen.getByRole('button', { name: '15 December 2026, Founding Day (synthetic)' }),
    );
    expect(screen.getByText('Holiday: Founding Day (synthetic)')).toBeOnTheScreen();
  });

  it('turns to other months, and back to today', async () => {
    answerApi(calendarApi({ 'get /calendar-days': { status: 500 } }));
    await openOn('Calendar');
    await fireEvent.press(await screen.findByRole('button', { name: 'Next month' }));
    expect(screen.getByRole('header', { name: 'January 2027' })).toBeOnTheScreen();
    expect(screen.getByRole('header', { name: '1 January 2027' })).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: /^31 December 2026/ }));
    expect(screen.getByRole('header', { name: 'December 2026' })).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Today' }));
    expect(
      screen.getByRole('button', { name: '10 December 2026, Today', selected: true }),
    ).toBeOnTheScreen();
  });

  it('chooses today again on the way back to this month', async () => {
    answerApi(calendarApi());
    await openOn('Calendar');
    await fireEvent.press(await screen.findByRole('button', { name: 'Next month' }));
    await fireEvent.press(screen.getByRole('button', { name: 'Previous month' }));
    expect(
      screen.getByRole('button', { name: '10 December 2026, Today', selected: true }),
    ).toBeOnTheScreen();
  });

  it('takes today from the user’s time zone', async () => {
    answerApi(calendarApi());
    // Already Friday in Cairo.
    await openOn('Calendar', new Date('2026-12-10T23:00:00Z'));
    expect(
      await screen.findByRole('button', { name: /^11 December 2026, Today/, selected: true }),
    ).toBeOnTheScreen();
  });

  it('says when a month can’t be loaded', async () => {
    answerApi(calendarApi({ 'get /calendar-events': { status: 403, data: envelope('no') } }));
    await openOn('Calendar');
    expect(await screen.findByRole('button', { name: 'Try again' })).toBeOnTheScreen();
    expect(screen.queryByText('Nothing planned')).toBeNull();
  });

  it('lists what is coming up, and searches it', async () => {
    answerApi(calendarApi());
    await openOn('Calendar');
    await fireEvent.press(await screen.findByRole('tab', { name: 'Coming up' }));
    expect(
      await screen.findByRole('button', {
        name: 'Design review (synthetic), 13 Dec 2026 · 14:00 – 15:30 · Room 2, Answer needed',
      }),
    ).toBeOnTheScreen();
    expect(requestsTo('get', '/calendar-events').at(-1)?.params).toMatchObject({
      ends_at__gte: '2026-12-09T22:00:00.000Z',
    });
    await fireEvent.changeText(screen.getByLabelText('Search events'), 'review');
    await act(async () => jest.advanceTimersByTime(300));
    await waitFor(() =>
      expect(requestsTo('get', '/calendar-events').at(-1)?.params.q).toBe('review'),
    );
    expect(screen.queryByRole('button', { name: 'New event' })).toBeNull();
  });
});

describe('an event', () => {
  async function openReview(routes: Record<string, MockAnswer | MockHandler> = {}) {
    answerApi(calendarApi(routes));
    const router = await openOn('Calendar');
    await fireEvent.press(await screen.findByRole('button', { name: /^13 December 2026/ }));
    await fireEvent.press(await screen.findByRole('button', { name: /^Design review/ }));
    await screen.findByText('Go through the panel drawings.');
    return router;
  }

  it('shows when it is, who planned it, and who comes', async () => {
    await openReview();
    expect(screen.getByText('13 Dec 2026 · 14:00 – 15:30')).toBeOnTheScreen();
    expect(screen.getByText('1 hour before')).toBeOnTheScreen();
    expect(screen.getByText(DANA.display_name)).toBeOnTheScreen();
    expect(screen.getByText(OMAR.display_name)).toBeOnTheScreen();
    expect(screen.getByText('Only the people invited')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Edit' })).toBeNull();
  });

  it('takes the user’s answer, which can be changed', async () => {
    let event = REVIEW_1;
    const url = `${ONE}/actions/respond`;
    await openReview({
      [`get ${ONE}`]: () => ok(event),
      [`post ${url}`]: () => {
        event = { ...event, my_response: 'accepted' };
        return ok(event);
      },
    });
    await fireEvent.press(screen.getByRole('button', { name: 'Accept' }));
    expect(await screen.findByText('You accepted')).toBeOnTheScreen();
    expect(sent('post', url)).toEqual({ response: 'accepted' });
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Accept' })).toBeNull());
    expect(screen.getByRole('button', { name: 'Decline' })).toBeOnTheScreen();
  });

  it('asks for no answer once it is over', async () => {
    const times = { starts_at: '2026-12-09T12:00:00Z', ends_at: '2026-12-09T13:30:00Z' };
    await openReview({ [`get ${ONE}`]: ok({ ...REVIEW_1, ...times, can_update: true }) });
    expect(screen.getByRole('button', { name: 'Edit' })).toBeOnTheScreen();
    for (const name of ['Accept', 'Decline', 'Cancel the event']) {
      expect(screen.queryByRole('button', { name })).toBeNull();
    }
  });

  it('asks for no answer once it is cancelled', async () => {
    const cancelled = { ...REVIEW_1, status: 'cancelled' as const, can_update: true };
    await openReview({ [`get ${ONE}`]: ok(cancelled) });
    expect(screen.getByText('Cancelled')).toBeOnTheScreen();
    for (const name of ['Accept', 'Decline', 'Edit', 'Cancel the event']) {
      expect(screen.queryByRole('button', { name })).toBeNull();
    }
  });

  it('is cancelled at the version shown, once confirmed', async () => {
    confirmWith('Cancel the event');
    const url = `${ONE}/actions/cancel`;
    const mine = { ...REVIEW_1, can_update: true, my_response: null };
    await openReview({ [`get ${ONE}`]: ok(mine), [`post ${url}`]: ok(mine) });
    expect(screen.queryByRole('button', { name: 'Accept' })).toBeNull();
    await fireEvent.press(screen.getByRole('button', { name: 'Cancel the event' }));
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({ version: 2 });
    expect(requestsTo('post', url)[0]?.headers.get('Idempotency-Key')).toBeTruthy();
  });
});

describe('planning an event', () => {
  const COLLEAGUE = {
    id: 'emp-omar',
    user_id: OMAR.id,
    full_name_en: OMAR.display_name,
    full_name_ar: null,
    department: { id: 'd-1', code: 'PRJ', name_en: 'Projects', name_ar: null },
  };
  const clock = (hours: number, minutes: number) => new Date(2026, 11, 13, hours, minutes);

  it('starts on the chosen day, invites people, and opens what it made', async () => {
    const created = syntheticEvent('ev-1', { title: 'Kick-off' });
    answerApi(
      calendarApi(
        {
          'get /employee-directory': page([COLLEAGUE]),
          'post /calendar-events': { status: 201, data: created },
          [`get ${ONE}`]: ok(created),
        },
        planner({ 'calendar.events.create': 'own' }),
      ),
    );
    const router = await openOn('Calendar');
    await fireEvent.press(await screen.findByRole('button', { name: /^13 December 2026/ }));
    await fireEvent.press(screen.getByRole('button', { name: 'New event' }));
    await fireEvent.changeText(await screen.findByLabelText('Title, required'), 'Kick-off');
    expect(
      screen.getByRole('button', { name: 'Start date, required: 13 Dec 2026' }),
    ).toBeOnTheScreen();
    await pickDate('Start time, required: Not chosen', clock(9, 0));
    await pickDate('End time, required: Not chosen', clock(10, 30));
    // With a grant of their own only, they can invite people and nothing wider.
    expect(screen.queryByRole('button', { name: /^Who sees it/ })).toBeNull();
    await fireEvent.press(screen.getByRole('button', { name: 'People invited: Not chosen' }));
    await fireEvent.press(await screen.findByRole('button', { name: /^Omar/ }));
    await fireEvent.press(screen.getByRole('button', { name: 'Done' }));
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    await waitFor(() => expect(router.getPathname()).toBe('/calendar/ev-1'));
    expect(sent('post', '/calendar-events')).toEqual({
      title: 'Kick-off',
      event_type: 'meeting',
      visibility: 'invitees',
      department_id: null,
      all_day: false,
      starts_at: '2026-12-13T07:00:00.000Z',
      ends_at: '2026-12-13T08:30:00.000Z',
      location: null,
      description: null,
      remind_minutes_before: null,
      attendee_user_ids: [OMAR.id],
    });
  });

  it('is for a department only when one is chosen', async () => {
    answerApi(calendarApi({}, planner({ 'calendar.events.create': 'department' })));
    await startApp('/calendar/new?date=2026-12-13');
    await fireEvent.changeText(await screen.findByLabelText('Title, required'), 'Training');
    await fireEvent.press(
      screen.getByRole('button', { name: 'Who sees it, required: Only the people invited' }),
    );
    expect(screen.queryByRole('button', { name: 'Everyone in the organization' })).toBeNull();
    await fireEvent.press(screen.getByRole('button', { name: 'A department' }));
    await fireEvent(screen.getByRole('switch', { name: 'All day' }), 'valueChange', true);
    expect(screen.queryByRole('button', { name: /^Start time/ })).toBeNull();
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    expect(requestsTo('post', '/calendar-events')).toHaveLength(0);
  });

  it.each([
    ['an event of someone else’s by the grant to manage them', DANA.id, 'invitees', 'organization'],
    ['one’s own with who sees it now, beyond one’s own grant', ME.id, 'organization', 'own'],
  ] as const)('edits %s', async (_what, organizer, visibility, manage) => {
    const event = { ...REVIEW_1, organizer: { ...DANA, id: organizer }, can_update: true };
    const grants = { 'calendar.events.create': 'own', 'calendar.events.manage': manage };
    answerApi(calendarApi({ [`get ${ONE}`]: ok({ ...event, visibility }) }, planner(grants)));
    await startApp('/calendar/ev-1/edit');
    await fireEvent.press(await screen.findByRole('button', { name: /^Who sees it, required/ }));
    expect(
      await screen.findByRole('button', { name: 'Everyone in the organization' }),
    ).toBeOnTheScreen();
  });

  it('edits one’s own event with everything it has', async () => {
    const mine = {
      ...REVIEW_1,
      organizer: { ...DANA, id: ME.id },
      can_update: true,
      remind_minutes_before: 45,
    };
    answerApi(
      calendarApi(
        { [`get ${ONE}`]: ok(mine), [`patch ${ONE}`]: ok(mine) },
        planner({ 'calendar.events.create': 'own' }),
      ),
    );
    await startApp('/calendar/ev-1/edit');
    const title = await screen.findByDisplayValue('Design review (synthetic)');
    expect(screen.getByRole('button', { name: 'Reminder: Minutes before: 45' })).toBeOnTheScreen();
    await fireEvent.changeText(title, 'Second review');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    await waitFor(() => expect(requestsTo('patch', ONE)).toHaveLength(1));
    expect(sent('patch', ONE)).toMatchObject({
      version: 2,
      title: 'Second review',
      starts_at: '2026-12-13T12:00:00.000Z',
      remind_minutes_before: 45,
      attendee_user_ids: [ME.id, OMAR.id],
    });
  });
});
