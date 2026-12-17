import type { AttendanceNow } from '../api/attendanceApi';
import type { CheckState } from './checkState';

const MINUTE = 60_000;
const minutesFrom = (start: string, end: number) => Math.max((end - Date.parse(start)) / MINUTE, 0);

/**
 * How long the user has been at work today, of how long today's plan is, both with the breaks: by
 * the clock, as the day's own figures come once it is over. Null before they first check in, and
 * without hours planned for today.
 */
export function workdayProgress(
  now: AttendanceNow | undefined,
  state: CheckState,
  today: string,
  at: number,
): { minutes: number; planned: number } | null {
  const day = now?.day;
  if (!day?.work || day.date !== today) return null;
  const planned = minutesFrom(day.work.starts_at, Date.parse(day.work.ends_at));
  if (planned === 0) return null;
  let minutes = 0;
  for (const { check_in_at: start, check_out_at: end } of day.attendance?.stays ?? []) {
    if (end !== null) minutes += minutesFrom(start, Date.parse(end));
  }
  const { checkedIn, checkedOutAt } = state;
  if (checkedIn) minutes += minutesFrom(checkedIn.at, at);
  // Checked out on this device, which the API doesn't know yet.
  else if (checkedOutAt && now?.open_stay) {
    minutes += minutesFrom(now.open_stay.check_in_at, Date.parse(checkedOutAt));
  }
  return checkedIn || minutes > 0 ? { minutes: Math.floor(minutes), planned } : null;
}
