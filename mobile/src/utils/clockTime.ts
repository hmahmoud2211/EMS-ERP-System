const pad = (value: number) => String(value).padStart(2, '0');

/** A picked time as the API's clock time (`HH:MM`, 24-hour), on the device's own clock. */
export function toClockTime(date: Date): string {
  return `${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

/** A clock time as a `Date` for the native picker: that time today on this device. None: now. */
export function fromClockTime(value: string | null | undefined): Date {
  const date = new Date();
  const match = /^(\d{2}):(\d{2})$/.exec(value ?? '');
  if (match) date.setHours(Number(match[1]), Number(match[2]), 0, 0);
  return date;
}
