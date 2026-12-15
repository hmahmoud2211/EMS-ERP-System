import { addDays, instantOf, wallTimeOf } from '@/utils/zonedTime';

import type { EventListItem } from '../api/calendarApi';

type Times = Pick<EventListItem, 'all_day' | 'starts_at' | 'ends_at' | 'starts_on' | 'ends_on'>;

/**
 * An event's first and last day as the user sees them: an all-day event's own dates, the same in
 * every time zone, and any other's in the user's time zone. One that ends at midnight ends the
 * day before.
 */
export function eventDays(event: Times, timeZone: string): { first: string; last: string } {
  if (event.all_day && event.starts_on && event.ends_on) {
    return { first: event.starts_on, last: event.ends_on };
  }
  const first = wallTimeOf(event.starts_at, timeZone).date;
  const last = wallTimeOf(new Date(Date.parse(event.ends_at) - 1), timeZone).date;
  return { first, last: last < first ? first : last };
}

/** The events of each day from `from` to `to`, one that runs for days under each of them. */
export function eventsByDay<Event extends Times>(
  events: readonly Event[],
  from: string,
  to: string,
  timeZone: string,
): Map<string, Event[]> {
  const days = new Map<string, Event[]>();
  for (const event of events) {
    const { first, last } = eventDays(event, timeZone);
    const end = last < to ? last : to;
    for (let day = first > from ? first : from; day <= end; day = addDays(day, 1)) {
      days.set(day, [...(days.get(day) ?? []), event]);
    }
  }
  return days;
}

/**
 * The instants an API list of these days asks for, a day wider on each side: all-day events are
 * stored as midnights in the organization's time zone, which may not be the user's.
 */
export function windowOf(from: string, to: string, timeZone: string) {
  const midnight = (date: string) => instantOf({ date, time: '00:00' }, timeZone);
  return {
    ends_at__gte: midnight(addDays(from, -1)),
    starts_at__lt: midnight(addDays(to, 2)),
  };
}

/** Whether the event has ended; it can't be answered or cancelled any more. */
export function isOver(event: Pick<EventListItem, 'ends_at'>, now = new Date()): boolean {
  return new Date(event.ends_at) < now;
}
