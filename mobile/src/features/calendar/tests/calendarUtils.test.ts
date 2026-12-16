import type { TFunction } from 'i18next';

import { createEventSchema, type EventValues } from '../schemas/eventSchema';
import { eventDays, eventsByDay, isOver, windowOf } from '../utils/eventDays';
import { audiencesOf, EMPTY_EVENT, toEventBody, toEventValues } from '../utils/eventValues';
import { DANA, OMAR, SITE_VISIT, syntheticEvent } from './calendarFixtures';

const CAIRO = 'Africa/Cairo';
const t = ((key: string) => key) as unknown as TFunction;

describe('an event’s days', () => {
  it('are the user’s own for a timed one, and the same everywhere for whole days', () => {
    const late = syntheticEvent('late', {
      starts_at: '2026-12-13T21:00:00Z',
      ends_at: '2026-12-13T22:30:00Z',
    });
    expect(eventDays(late, 'UTC')).toEqual({ first: '2026-12-13', last: '2026-12-13' });
    expect(eventDays(late, CAIRO)).toEqual({ first: '2026-12-13', last: '2026-12-14' });
    for (const zone of [CAIRO, 'Pacific/Honolulu', 'Pacific/Kiritimati']) {
      expect(eventDays(SITE_VISIT, zone)).toEqual({ first: '2026-12-13', last: '2026-12-14' });
    }
  });

  it('don’t reach into the day it ends at midnight', () => {
    const evening = syntheticEvent('evening', {
      starts_at: '2026-12-13T20:00:00Z',
      ends_at: '2026-12-13T22:00:00Z',
    });
    expect(eventDays(evening, CAIRO)).toEqual({ first: '2026-12-13', last: '2026-12-13' });
  });

  it('list it under each day that is shown', () => {
    const days = eventsByDay([SITE_VISIT], '2026-12-14', '2026-12-20', CAIRO);
    expect([...days.keys()]).toEqual(['2026-12-14']);
  });

  it('ask the API for a day more on each side', () => {
    expect(windowOf('2026-12-06', '2026-12-12', CAIRO)).toEqual({
      ends_at__gte: '2026-12-04T22:00:00.000Z',
      starts_at__lt: '2026-12-13T22:00:00.000Z',
    });
  });

  it('end it at its last instant', () => {
    expect(isOver(SITE_VISIT, new Date('2026-12-14T21:59:00Z'))).toBe(false);
    expect(isOver(SITE_VISIT, new Date('2026-12-14T22:01:00Z'))).toBe(true);
  });
});

describe('the event form', () => {
  const filled: EventValues = {
    ...EMPTY_EVENT,
    title: ' Kick-off ',
    start_date: '2026-12-13',
    start_time: '14:00',
    end_time: '15:30',
    reminder: '٣٠',
    attendees: [{ id: 'u-omar', label: 'Omar (synthetic)' }],
  };

  function problems(values: Partial<EventValues>) {
    const result = createEventSchema(t).safeParse({ ...filled, ...values });
    return Object.fromEntries(
      (result.error?.issues ?? []).map(({ path, message }) => [path.join('.'), message]),
    );
  }

  it('sends instants for a timed event, on the user’s clock', () => {
    expect(toEventBody(filled, CAIRO)).toEqual({
      title: 'Kick-off',
      event_type: 'meeting',
      visibility: 'invitees',
      department_id: null,
      all_day: false,
      starts_at: '2026-12-13T12:00:00.000Z',
      ends_at: '2026-12-13T13:30:00.000Z',
      location: null,
      description: null,
      remind_minutes_before: 30,
      attendee_user_ids: ['u-omar'],
    });
  });

  it('sends only days for whole days, and a department only with its audience', () => {
    const body = toEventBody(
      { ...filled, all_day: true, end_date: '2026-12-14', department_id: 'd-1' },
      CAIRO,
    );
    expect(body).toMatchObject({ starts_on: '2026-12-13', ends_on: '2026-12-14' });
    expect(body).not.toHaveProperty('starts_at');
    expect(body.department_id).toBeNull();
    const shared = toEventBody(
      { ...filled, visibility: 'department', department_id: 'd-1' },
      CAIRO,
    );
    expect(shared.department_id).toBe('d-1');
  });

  it('reads an event back into the fields it came from', () => {
    const event = syntheticEvent('Review', {
      attendees: [
        { user: DANA, response: 'accepted', responded_at: null },
        { user: null, response: 'pending', responded_at: null },
        { user: OMAR, response: 'pending', responded_at: null },
      ],
      remind_minutes_before: 0,
    });
    const values = toEventValues(event, CAIRO);
    expect(values).toMatchObject({
      start_date: '2026-12-13',
      start_time: '14:00',
      end_date: null,
      end_time: '15:30',
      reminder: '0',
    });
    expect(values.attendees.map(({ id }) => id)).toEqual([DANA.id, OMAR.id]);
    expect(toEventBody(values, CAIRO)).toMatchObject({
      starts_at: '2026-12-13T12:00:00.000Z',
      ends_at: '2026-12-13T13:30:00.000Z',
      remind_minutes_before: 0,
    });
    expect(toEventValues(SITE_VISIT, 'Pacific/Honolulu')).toMatchObject({
      all_day: true,
      start_date: '2026-12-13',
      end_date: '2026-12-14',
      start_time: null,
    });
  });

  it('checks what the API would refuse', () => {
    const required = 'validation.required';
    expect(problems({})).toEqual({});
    expect(problems({ title: ' ', start_date: null, start_time: null, end_time: null })).toEqual({
      title: required,
      start_date: required,
      start_time: required,
      end_time: required,
    });
    expect(problems({ visibility: 'department' })).toEqual({ department_id: required });
    expect(problems({ end_time: '14:00' })).toEqual({ end_time: 'calendar.timeOrder' });
    // Past midnight: the next day is after.
    expect(problems({ end_date: '2026-12-14', end_time: '01:00' })).toEqual({});
    expect(problems({ end_date: '2026-12-12' })).toEqual({ end_date: 'validation.dateOrder' });
    expect(problems({ all_day: true, start_time: null, end_time: null })).toEqual({});
    expect(problems({ all_day: true, end_date: '2027-12-13' })).toEqual({});
    expect(problems({ all_day: true, end_date: '2027-12-14' })).toEqual({
      end_date: 'calendar.tooLong',
    });
  });

  it('offers the audiences a grant reaches', () => {
    expect(audiencesOf('own')).toEqual(['invitees']);
    expect(audiencesOf(null)).toEqual(['invitees']);
    expect(audiencesOf('department')).toEqual(['invitees', 'department']);
    expect(audiencesOf('organization')).toContain('organization');
  });
});
