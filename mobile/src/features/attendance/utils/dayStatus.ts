import type { AttendanceDay } from '../api/attendanceApi';
import type { DayStatus } from '../constants/looks';

/**
 * Where a day stands. A working day that is over with nothing recorded is said to be so, and not
 * called an absence: only the organization's own rule records those (D-104).
 */
export function dayStatus(day: AttendanceDay, today: string): DayStatus {
  if (day.attendance) return day.attendance.status;
  if (day.time_off === 'full') return 'on_leave';
  if (day.work) return day.date < today ? 'unrecorded' : 'planned';
  if (day.kind === 'holiday') return 'holiday';
  return day.kind === null ? 'unplanned' : 'day_off';
}

const FIGURES = {
  worked: 'worked_minutes',
  late: 'late_minutes',
  early: 'early_leave_minutes',
  extra: 'extra_minutes',
  overtime: 'overtime_minutes',
} as const;
export type Figure = keyof typeof FIGURES;
export const ALL_FIGURES = Object.keys(FIGURES) as Figure[];

/** A day's minutes, without the ones there are none of. */
export function dayFigures<Wanted extends Figure>(
  { attendance }: AttendanceDay,
  wanted: readonly Wanted[],
): { figure: Wanted; minutes: number }[] {
  return wanted
    .map((figure) => ({ figure, minutes: attendance?.[FIGURES[figure]] ?? 0 }))
    .filter(({ minutes }) => minutes > 0);
}

/** Its check-ins and check-outs can't change by themselves any more: only then is it corrected. */
export function isOver(day: AttendanceDay, today: string): boolean {
  return day.attendance ? day.attendance.is_closed : day.date < today;
}
