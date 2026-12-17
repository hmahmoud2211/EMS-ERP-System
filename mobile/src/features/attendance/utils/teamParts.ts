import type { StatusTone } from '@/theme';

import type { BoardItem } from '../api/attendanceApi';
import type { DayStatus } from '../constants/looks';
import { dayStatus } from './dayStatus';

/** Where people stand today, in the order they are shown; each has its label under
 * `attendance.team`. */
export const TEAM_PARTS = [
  { part: 'working', tone: 'info' },
  { part: 'done', tone: 'success' },
  { part: 'expected', tone: 'warning' },
  { part: 'absent', tone: 'danger' },
  { part: 'leave', tone: 'accent' },
  { part: 'free', tone: 'neutral' },
] as const satisfies readonly { part: string; tone: StatusTone }[];

export type TeamPart = (typeof TEAM_PARTS)[number]['part'];

const PART_OF: Record<DayStatus, TeamPart> = {
  open: 'working',
  present: 'done',
  incomplete: 'done',
  off: 'done',
  planned: 'expected',
  unrecorded: 'expected',
  absent: 'absent',
  on_leave: 'leave',
  holiday: 'free',
  day_off: 'free',
  unplanned: 'free',
};

/** How many people are in each part. */
export function countTeam(people: readonly BoardItem[], today: string): Record<TeamPart, number> {
  const counts = { working: 0, done: 0, expected: 0, absent: 0, leave: 0, free: 0 };
  for (const { day } of people) counts[PART_OF[dayStatus(day, today)]] += 1;
  return counts;
}
