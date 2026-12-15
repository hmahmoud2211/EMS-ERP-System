/** A clock reading: a calendar date (`YYYY-MM-DD`) and a time (`HH:MM`), in some time zone. */
export interface WallTime {
  date: string;
  time: string;
}

const formatters = new Map<string, Intl.DateTimeFormat>();

function formatterFor(timeZone: string): Intl.DateTimeFormat {
  let formatter = formatters.get(timeZone);
  if (formatter === undefined) {
    formatter = new Intl.DateTimeFormat('en-US-u-ca-gregory-nu-latn', {
      timeZone,
      hourCycle: 'h23',
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    });
    formatters.set(timeZone, formatter);
  }
  return formatter;
}

/** What a clock in the time zone shows at an instant, such as the API's `starts_at`. */
export function wallTimeOf(instant: string | Date, timeZone: string): WallTime {
  const date = typeof instant === 'string' ? new Date(instant) : instant;
  const parts = Object.fromEntries(
    formatterFor(timeZone)
      .formatToParts(date)
      .map((part) => [part.type, part.value]),
  );
  return {
    date: `${parts.year}-${parts.month}-${parts.day}`,
    time: `${parts.hour}:${parts.minute}`,
  };
}

function asUtc({ date, time }: WallTime): number {
  return Date.parse(`${date}T${time}:00Z`);
}

/**
 * The instant, as the API's UTC timestamp, at which clocks in the time zone show this date and
 * time: what someone picks in a form is in their own time zone, not the device's. An hour the
 * clocks skip in spring is read as the hour after.
 */
export function instantOf(wall: WallTime, timeZone: string): string {
  const wanted = asUtc(wall);
  let at = wanted;
  // The offset depends on the instant, which depends on the offset: twice is enough around a
  // change of the clocks.
  for (let pass = 0; pass < 2; pass += 1) {
    const offset = asUtc(wallTimeOf(new Date(at), timeZone)) - at;
    at = wanted - offset;
  }
  return new Date(at).toISOString();
}

/** The calendar date `days` later, or earlier when negative. */
export function addDays(date: string, days: number): string {
  const at = new Date(`${date}T00:00:00Z`);
  at.setUTCDate(at.getUTCDate() + days);
  return at.toISOString().slice(0, 10);
}
