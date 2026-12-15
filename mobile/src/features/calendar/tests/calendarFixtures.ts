import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import type { MockAnswer } from '@tests/utils/mockTransport';

import type { CalendarDays, EventListItem, EventRead } from '../api/calendarApi';

// A synthetic calendar (Rule §25), read in Cairo on Thursday 10 December 2026 at 10:00.
export const NOW = new Date('2026-12-10T08:00:00Z');
const AT = '2026-12-01T09:00:00Z';
export const ME = syntheticUser();
export const DANA = { id: 'u-dana', email: 'dana@example.test', display_name: 'Dana (synthetic)' };
export const OMAR = { id: 'u-omar', email: 'omar@example.test', display_name: 'Omar (synthetic)' };

/** Someone in Cairo with these calendar grants, and the staff directory. */
export function planner(permissions: Record<string, string> = {}): MockAnswer {
  const modules = ['calendar', 'employees'];
  return {
    status: 200,
    data: syntheticBootstrap({
      permissions: {
        'calendar.view': 'organization',
        'employees.directory.view': 'organization',
        ...permissions,
      },
      modules,
      feature_flags: Object.fromEntries(modules.map((id) => [`module.${id}`, true])),
      user: syntheticUser({ timezone: 'Africa/Cairo' }),
    }),
  };
}

export function syntheticEvent(id: string, overrides: Partial<EventRead> = {}): EventRead {
  return {
    id,
    title: `${id} (synthetic)`,
    description: null,
    location: null,
    event_type: 'meeting',
    visibility: 'invitees',
    department: null,
    organizer: DANA,
    status: 'scheduled',
    all_day: false,
    starts_at: '2026-12-13T12:00:00Z',
    ends_at: '2026-12-13T13:30:00Z',
    starts_on: null,
    ends_on: null,
    my_response: null,
    remind_minutes_before: null,
    attendees: [],
    can_update: false,
    version: 2,
    created_at: AT,
    updated_at: AT,
    ...overrides,
  };
}

export const REVIEW = syntheticEvent('Design review', {
  location: 'Room 2',
  my_response: 'pending',
  description: 'Go through the panel drawings.',
  remind_minutes_before: 60,
  attendees: [
    {
      user: { ...OMAR, id: ME.id, display_name: ME.display_name },
      response: 'pending',
      responded_at: null,
    },
    { user: OMAR, response: 'accepted', responded_at: AT },
  ],
});
/** Two whole days, the same days in every time zone. */
export const SITE_VISIT = syntheticEvent('Site visit', {
  event_type: 'company',
  visibility: 'organization',
  all_day: true,
  starts_at: '2026-12-12T22:00:00Z',
  ends_at: '2026-12-14T22:00:00Z',
  starts_on: '2026-12-13',
  ends_on: '2026-12-14',
});

export const listed = (event: EventRead): EventListItem => event;

/** A week off on Friday and Saturday, with one holiday. */
export function calendarDays(): CalendarDays {
  const day = { start_time: null, end_time: null, holiday: null };
  const holiday = { id: 'h-1', name_en: 'Founding Day (synthetic)', name_ar: null };
  return {
    calendar: { id: 'wc-1', name_en: 'Head office (synthetic)', name_ar: null },
    timezone: 'Africa/Cairo',
    working_days: '21',
    days: [
      { ...day, date: '2026-12-11', kind: 'day_off' },
      { ...day, date: '2026-12-15', kind: 'holiday', holiday },
    ],
  };
}
