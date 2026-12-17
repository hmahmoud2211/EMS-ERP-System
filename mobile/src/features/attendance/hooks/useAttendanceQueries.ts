import { useQuery } from '@tanstack/react-query';

import { isNotFound, resourceQueries } from '@/api';
import { AFTER_APPROVAL_ACTION } from '@/features/approvals';
import { KEPT_OFFLINE } from '@/offline';

import { attendanceApi, attendanceSettingsApi, boardApi, reportApi } from '../api/attendanceApi';
import { correctionsApi, overtimeApi, ownCorrectionsApi, ownOvertimeApi } from '../api/requestsApi';

/** The organization's way of counting days, by key: `useAttendanceSettingsQuery`. */
export const attendanceSettingsKey = ['attendance-settings'] as const;

export const attendanceKeys = {
  all: ['attendance'] as const,
  now: ['attendance', 'now'] as const,
  days: (employeeId: string | null, first: string, last: string) =>
    ['attendance', 'days', employeeId ?? 'me', first, last] as const,
};

export const board = resourceQueries('attendance-board', boardApi, { counted: true });
export const report = resourceQueries('attendance-report', reportApi, { counted: true });
export const corrections = resourceQueries('attendance-corrections', correctionsApi);
export const ownCorrections = resourceQueries('own-attendance-corrections', ownCorrectionsApi);
export const overtime = resourceQueries('overtime-requests', overtimeApi);
export const ownOvertime = resourceQueries('own-overtime-requests', ownOvertimeApi);

/** Everything that shows a day of somebody's attendance. */
export const AFTER_ATTENDANCE_CHANGE = [attendanceKeys.all, board.keys.all, report.keys.all];

/** What a correction or overtime touches once it is sent, changed, or withdrawn: with no step to
 * wait for, it counts at once. */
export const AFTER_REQUEST_CHANGE = [
  ...AFTER_ATTENDANCE_CHANGE,
  corrections.keys.all,
  ownCorrections.keys.all,
  overtime.keys.all,
  ownOvertime.keys.all,
  ...AFTER_APPROVAL_ACTION,
];

/** Where one's own day stands. Kept on the device, to check in and out without a network. */
export function useAttendanceNowQuery(enabled: boolean) {
  return useQuery({
    queryKey: attendanceKeys.now,
    queryFn: ({ signal }) => attendanceApi.now(signal),
    enabled,
    ...KEPT_OFFLINE,
  });
}

/** Whether the user works here themselves: somebody who only runs the system has no days of their
 * own. Taken for granted until the API says otherwise. */
export function useIsEmployee(enabled: boolean): boolean {
  const { error } = useAttendanceNowQuery(enabled);
  return !isNotFound(error);
}

/** Up to 31 days of one employee. One's own (`null`) are kept on the device; nobody else's. */
export function useAttendanceDaysQuery(
  employeeId: string | null,
  first: string,
  last: string,
  enabled = true,
) {
  return useQuery({
    queryKey: attendanceKeys.days(employeeId, first, last),
    queryFn: ({ signal }) =>
      attendanceApi.days(employeeId, { start_date: first, end_date: last }, signal),
    enabled,
    ...(employeeId === null ? KEPT_OFFLINE : {}),
  });
}

export function useAttendanceSettingsQuery(enabled: boolean) {
  return useQuery({
    queryKey: attendanceSettingsKey,
    queryFn: ({ signal }) => attendanceSettingsApi.get(signal),
    enabled,
  });
}
