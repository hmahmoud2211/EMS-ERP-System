import { instantOf, wallTimeOf } from '@/utils/zonedTime';
import { orNull, toWholeNumber } from '@/validation/fields';

import type { EventCreate, EventRead, EventVisibility } from '../api/calendarApi';
import type { EventValues } from '../schemas/eventSchema';

export const EMPTY_EVENT: EventValues = {
  title: '',
  event_type: 'meeting',
  visibility: 'invitees',
  department_id: null,
  all_day: false,
  start_date: null,
  start_time: null,
  end_date: null,
  end_time: null,
  location: '',
  description: '',
  reminder: '',
  attendees: [],
};

/** An event in the form's fields, its times on the user's clock. */
export function toEventValues(event: EventRead, timeZone: string): EventValues {
  const start = wallTimeOf(event.starts_at, timeZone);
  const end = wallTimeOf(event.ends_at, timeZone);
  const [startDate, endDate] = event.all_day
    ? [event.starts_on, event.ends_on]
    : [start.date, end.date];
  return {
    title: event.title,
    event_type: event.event_type,
    visibility: event.visibility,
    department_id: event.department?.id ?? null,
    all_day: event.all_day,
    start_date: startDate,
    start_time: event.all_day ? null : start.time,
    end_date: endDate === startDate ? null : endDate,
    end_time: event.all_day ? null : end.time,
    location: event.location ?? '',
    description: event.description ?? '',
    reminder: event.remind_minutes_before === null ? '' : String(event.remind_minutes_before),
    attendees: event.attendees.flatMap(({ user }) =>
      user ? [{ id: user.id, label: user.display_name }] : [],
    ),
  };
}

/** The API takes days for an all-day event and instants for any other, never both. */
function times(values: EventValues, timeZone: string) {
  // The schema has checked that each is there.
  const start = values.start_date ?? '';
  const end = values.end_date ?? start;
  if (values.all_day) return { all_day: true, starts_on: start, ends_on: end };
  return {
    all_day: false,
    starts_at: instantOf({ date: start, time: values.start_time ?? '' }, timeZone),
    ends_at: instantOf({ date: end, time: values.end_time ?? '' }, timeZone),
  };
}

export function toEventBody(values: EventValues, timeZone: string): EventCreate {
  return {
    title: values.title.trim(),
    event_type: values.event_type,
    visibility: values.visibility,
    department_id: values.visibility === 'department' ? values.department_id : null,
    ...times(values, timeZone),
    location: orNull(values.location),
    description: orNull(values.description),
    remind_minutes_before: toWholeNumber(values.reminder),
    attendee_user_ids: values.attendees.map(({ id }) => id),
  };
}

// How far each scope of a grant reaches (D-093): whoever has only their own can invite people.
const REACH: Record<string, readonly EventVisibility[]> = {
  department: ['invitees', 'department'],
  branch: ['invitees', 'department'],
  organization: ['invitees', 'department', 'organization'],
  all: ['invitees', 'department', 'organization'],
};

/** Whom an event may be for under a grant of this scope; the API checks it as well. */
export function audiencesOf(scope: string | null): readonly EventVisibility[] {
  return REACH[scope ?? ''] ?? ['invitees'];
}
