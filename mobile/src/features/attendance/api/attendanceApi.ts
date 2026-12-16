import { apiClient, resourceApi, type Schema } from '@/api';

export type AttendanceNow = Schema<'AttendanceNow'>;
export type AttendanceDay = Schema<'AttendanceDay'>;
export type AttendanceDays = Schema<'EmployeeAttendanceDays'>;
export type Stay = Schema<'StayRead'>;
export type WorkMode = Schema<'WorkMode'>;
export type BoardItem = Schema<'AttendanceBoardItem'>;
export type ReportItem = Schema<'AttendanceReportItem'>;
export type EmployeeSummary = Schema<'EmployeeSummary'>;
export type AttendanceSettings = Schema<'AttendanceSettingsRead'>;

/** Checking in and out (D-104) goes through `sendOrKeep`, as it works without a network. */
export const CHECK_PATH = '/me/attendance/actions';

/**
 * What was worked (D-104): one's own days, which need no permission, and other people's. Used
 * only through this feature's hooks (Rule §8).
 */
export const attendanceApi = {
  async now(signal?: AbortSignal): Promise<AttendanceNow> {
    return (await apiClient.get<AttendanceNow>('/me/attendance', { signal })).data;
  },
  /** At most 31 days, of one employee, or one's own. */
  async days(
    employeeId: string | null,
    period: { start_date: string; end_date: string },
    signal?: AbortSignal,
  ): Promise<AttendanceDays> {
    const own = employeeId === null;
    const path = own ? '/me/attendance-days' : '/attendance-days';
    const params = own ? period : { employee_id: employeeId, ...period };
    return (await apiClient.get<AttendanceDays>(path, { params, signal })).data;
  },
};

/** One date, everybody the user may see. */
export const boardApi = resourceApi<BoardItem, never, never, never>(
  '/attendance-board',
  'employee_code',
);

/** What up to 31 days came to, for each of them. */
export const reportApi = resourceApi<ReportItem, never, never, never>(
  '/attendance-report',
  'employee_code',
);

export const attendanceSettingsApi = {
  async get(signal?: AbortSignal): Promise<AttendanceSettings> {
    return (await apiClient.get<AttendanceSettings>('/attendance-settings', { signal })).data;
  },
  async replace(body: Schema<'AttendanceSettingsUpdate'>): Promise<AttendanceSettings> {
    return (await apiClient.put<AttendanceSettings>('/attendance-settings', body)).data;
  },
};
