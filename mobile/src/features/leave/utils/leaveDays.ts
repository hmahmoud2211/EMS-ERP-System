import { addDays } from '@/utils/zonedTime';

/** A leave of one day is all of it, or its first or second half. */
export const DAY_PARTS = ['full', 'morning', 'afternoon'] as const;
export type DayPart = (typeof DAY_PARTS)[number];

export interface LeaveSpan {
  starts_on: string;
  ends_on: string;
  /** The first day is worked until midday. */
  starts_midday: boolean;
  /** The last day is worked from midday on. */
  ends_midday: boolean;
}

/** Which part of its only day a leave takes; null for one of several days. */
export function partOf(leave: LeaveSpan): DayPart | null {
  if (leave.starts_on !== leave.ends_on) return null;
  if (leave.starts_midday) return 'afternoon';
  return leave.ends_midday ? 'morning' : 'full';
}

/** The same the other way round. */
export function halvesOf(part: DayPart): Pick<LeaveSpan, 'starts_midday' | 'ends_midday'> {
  return { starts_midday: part === 'afternoon', ends_midday: part === 'morning' };
}

/** Who is away on each day from `from` to `to`, a leave of some days under each of them. */
export function awayByDay<Entry extends Pick<LeaveSpan, 'starts_on' | 'ends_on'>>(
  entries: readonly Entry[],
  from: string,
  to: string,
): Map<string, Entry[]> {
  const days = new Map<string, Entry[]>();
  for (const entry of entries) {
    const last = entry.ends_on < to ? entry.ends_on : to;
    const first = entry.starts_on > from ? entry.starts_on : from;
    for (let day = first; day <= last; day = addDays(day, 1)) {
      days.set(day, [...(days.get(day) ?? []), entry]);
    }
  }
  return days;
}
