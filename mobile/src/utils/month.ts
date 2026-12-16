import { addDays } from '@/utils/zonedTime';

const DAYS_IN_WEEK = 7;
/** The first column of a month: Sunday, the start of the working week in Egypt (D-096). */
export const WEEK_STARTS_ON = 7;

/** The first day of a calendar date's month, which stands for the month. */
export function monthOf(date: string): string {
  return `${date.slice(0, 8)}01`;
}

/** The month `count` months later, or earlier when negative. */
export function addMonths(month: string, count: number): string {
  const at = new Date(`${month}T00:00:00Z`);
  at.setUTCMonth(at.getUTCMonth() + count);
  return at.toISOString().slice(0, 10);
}

/** A calendar date's ISO weekday: Monday 1 to Sunday 7. */
export function weekdayOf(date: string): number {
  return new Date(`${date}T00:00:00Z`).getUTCDay() || DAYS_IN_WEEK;
}

/** The weekdays in the order of a month's columns. */
export const WEEKDAYS: readonly number[] = Array.from(
  { length: DAYS_IN_WEEK },
  (_, index) => ((WEEK_STARTS_ON - 1 + index) % DAYS_IN_WEEK) + 1,
);

/** A month in whole weeks, with the days of its neighbours that fill the first and last one. */
export function weeksOf(month: string): string[][] {
  const before = WEEKDAYS.indexOf(weekdayOf(month));
  const next = addMonths(month, 1);
  const weeks: string[][] = [];
  for (let first = addDays(month, -before); first < next; first = addDays(first, DAYS_IN_WEEK)) {
    weeks.push(WEEKDAYS.map((_, index) => addDays(first, index)));
  }
  return weeks;
}

/** The first and last day of a month. */
export function monthWindow(month: string): { first: string; last: string } {
  return { first: month, last: addDays(addMonths(month, 1), -1) };
}
