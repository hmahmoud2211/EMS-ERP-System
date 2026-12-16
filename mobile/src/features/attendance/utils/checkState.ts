import type { SyncEntry } from '@/offline';

import { type AttendanceNow, CHECK_PATH, type WorkMode } from '../api/attendanceApi';

/** Checking in and out goes in the order it happened. */
export const CHECK_LANE = 'attendance';
export type CheckAction = 'in' | 'out';

export const checkPath = (action: CheckAction) => `${CHECK_PATH}/check-${action}`;

export interface CheckState {
  /** Since when, and how they work; null while they aren't checked in. */
  checkedIn: { at: string; mode: WorkMode | null } | null;
  /** When they checked out, while that is only on this device. */
  checkedOutAt: string | null;
  /** What is shown is only on this device so far. */
  kept: boolean;
  canCheckIn: boolean;
  canCheckOut: boolean;
}

interface CheckBody {
  occurred_at?: string;
  work_mode?: WorkMode;
}

/**
 * Where the user stands: what the API last said, and after it what this device hasn't sent yet.
 * When the device knows nothing, both are offered, and the API decides once it is reached.
 */
export function checkState(
  now: AttendanceNow | undefined,
  waiting: readonly SyncEntry[],
): CheckState {
  const last = waiting.at(-1);
  if (last) {
    const { occurred_at: at = new Date(last.madeAt).toISOString(), work_mode: mode } =
      last.body as CheckBody;
    const isIn = last.path === checkPath('in');
    return {
      checkedIn: isIn ? { at, mode: mode ?? null } : null,
      checkedOutAt: isIn ? null : at,
      kept: true,
      canCheckIn: !isIn,
      canCheckOut: isIn,
    };
  }
  const stay = now?.open_stay ?? null;
  return {
    checkedIn: stay && { at: stay.check_in_at, mode: stay.work_mode },
    checkedOutAt: null,
    kept: false,
    canCheckIn: now === undefined || now.can_check_in,
    canCheckOut: now === undefined || stay !== null,
  };
}

/** They are still checked in on a day before: they forgot to check out, and can start anew. */
export function forgotToCheckOut(now: AttendanceNow | undefined, today: string): boolean {
  return Boolean(now?.open_stay && now.day && now.day.date < today);
}
