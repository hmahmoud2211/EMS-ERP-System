const pad = (value: number) => String(value).padStart(2, '0');

/** A picked day as the API's calendar date (`YYYY-MM-DD`), from the device's own calendar. */
export function toCalendarDate(date: Date): string {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

/**
 * A calendar date as a `Date` for the native picker: noon on that day on this device, so no time
 * zone moves it to the day before or after. No date: today.
 */
export function fromCalendarDate(value: string | null | undefined): Date {
  const [year, month, day] = (value ?? '').split('-').map(Number);
  if (!year || !month || !day) {
    const today = new Date();
    today.setHours(12, 0, 0, 0);
    return today;
  }
  return new Date(year, month - 1, day, 12);
}

/** A calendar date from outside the app's own code, such as a link's, or '' for anything else. */
export function readCalendarDate(value: string | undefined): string {
  const [date = ''] = /^\d{4}-\d{2}-\d{2}$/.exec(value ?? '') ?? [];
  const at = new Date(`${date}T00:00:00Z`);
  return !Number.isNaN(at.getTime()) && at.toISOString().startsWith(date) ? date : '';
}
