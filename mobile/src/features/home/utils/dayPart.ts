export type DayPart = 'morning' | 'afternoon' | 'evening';

/** The part of the day a clock time (`HH:MM`) is in, to greet by. */
export function dayPart(time: string): DayPart {
  const hour = Number(time.slice(0, 2));
  if (hour >= 5 && hour < 12) return 'morning';
  return hour >= 12 && hour < 17 ? 'afternoon' : 'evening';
}
