import { addDays, instantOf } from '@/utils/zonedTime';

/** A check-in and its check-out as clock times (`HH:MM`), in the user's time zone. */
export interface StayTimes {
  check_in: string | null;
  check_out: string | null;
}

/** The calendar dates those times fall on. */
export interface StayDates {
  check_in: string;
  check_out: string;
}

interface PlannedHours {
  starts_at: string;
  ends_at: string;
}

// Somebody may come this long before their shift, as for the API (D-104).
const BEFORE_THE_START_MS = 4 * 60 * 60_000;

/**
 * The date of a day's first check-in. A night shift is one day's work on two dates, so half past
 * midnight belongs to the evening before, and ten to midnight to the shift that begins then.
 */
function firstDate(
  workDate: string,
  time: string,
  planned: PlannedHours | null,
  timeZone: string,
): string {
  if (!planned) return workDate;
  const from = Date.parse(planned.starts_at) - BEFORE_THE_START_MS;
  const until = Date.parse(planned.ends_at);
  const fits = (date: string) => {
    const at = Date.parse(instantOf({ date, time }, timeZone));
    return at >= from && at < until;
  };
  const dates = [workDate, addDays(workDate, -1), addDays(workDate, 1)];
  return dates.find(fits) ?? workDate;
}

/**
 * The dates of a day's times, which follow one another: one that isn't later than the one before
 * it is on the next day. So only clock times have to be entered, and the form shows the dates.
 */
export function stayDates(
  stays: readonly StayTimes[],
  workDate: string,
  planned: PlannedHours | null,
  timeZone: string,
): StayDates[] {
  let last: { date: string; time: string } | null = null;
  const next = (time: string | null): string => {
    if (time === null) return last?.date ?? workDate;
    let date: string;
    if (last === null) date = firstDate(workDate, time, planned, timeZone);
    else date = time > last.time ? last.date : addDays(last.date, 1);
    last = { date, time };
    return date;
  };
  return stays.map((stay) => ({
    check_in: next(stay.check_in),
    check_out: next(stay.check_out),
  }));
}
