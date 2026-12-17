import { weekdayOf } from '@/utils/month';
import { addDays } from '@/utils/zonedTime';

import type { EntryBody, OwnWeek, TimesheetEntry } from '../api/timesheetsApi';

const DAYS_IN_WEEK = 7;

export interface WeekDay {
  date: string;
  minutes: number;
  /** Each with its place in the whole week, from 1, by which it is opened. */
  entries: { entry: TimesheetEntry; position: number }[];
}

export function totalMinutes(entries: readonly { minutes: number }[]): number {
  return entries.reduce((total, entry) => total + entry.minutes, 0);
}

/** A week's days, each with its entries in their order. */
export function daysOf(startsOn: string, entries: readonly TimesheetEntry[]): WeekDay[] {
  return Array.from({ length: DAYS_IN_WEEK }, (_, index) => {
    const date = addDays(startsOn, index);
    const ofDay = entries
      .map((entry, at) => ({ entry, position: at + 1 }))
      .filter(({ entry }) => entry.work_date === date);
    return { date, entries: ofDay, minutes: totalMinutes(ofDay.map(({ entry }) => entry)) };
  });
}

/** What is sent of an entry. */
export function toEntryBody(entry: TimesheetEntry): EntryBody {
  return {
    work_date: entry.work_date,
    activity_code_id: entry.activity_code.id,
    cost_center_id: entry.cost_center?.id ?? null,
    minutes: entry.minutes,
    note: entry.note,
  };
}

const isSame = (one: TimesheetEntry, other: TimesheetEntry) =>
  JSON.stringify(toEntryBody(one)) === JSON.stringify(toEntryBody(other));

/**
 * A week's entries with one added (no `before`), changed, or removed (no `after`), by day as the
 * API keeps them. Null when the one to change isn't there any more: the week changed meanwhile.
 */
export function withEntry(
  entries: readonly TimesheetEntry[],
  before: TimesheetEntry | null,
  after: TimesheetEntry | null,
): TimesheetEntry[] | null {
  const at = before ? entries.findIndex((entry) => isSame(entry, before)) : entries.length;
  if (at < 0) return null;
  const next = [...entries.slice(0, at), ...(after ? [after] : []), ...entries.slice(at + 1)];
  // Stable: within a day, the order stays.
  return next.sort((one, other) => one.work_date.localeCompare(other.work_date));
}

/**
 * The week of a day, from the weeks this device has read: without a network, the app still knows
 * where a week begins. One it never read is taken as empty, and the API decides once it is reached.
 */
export function weekFromKnown(
  day: string,
  known: readonly OwnWeek[],
  today: string,
): OwnWeek | null {
  const read = known.find((week) => week.starts_on <= day && day <= week.ends_on);
  if (read) return read;
  const [other] = known;
  if (!other) return null;
  const since = (weekdayOf(day) - weekdayOf(other.starts_on) + DAYS_IN_WEEK) % DAYS_IN_WEEK;
  const startsOn = addDays(day, -since);
  return {
    starts_on: startsOn,
    ends_on: addDays(startsOn, DAYS_IN_WEEK - 1),
    version: null,
    can_change: startsOn <= today,
    timesheet: null,
  };
}
