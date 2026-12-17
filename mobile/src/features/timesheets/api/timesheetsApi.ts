import { apiClient, resourceApi, type Schema } from '@/api';

export type OwnWeek = Schema<'OwnWeekRead'>;
export type TimesheetItem = Schema<'TimesheetListItem'>;
export type TimesheetRead = Schema<'TimesheetRead'>;
export type TimesheetEntry = Schema<'TimesheetEntryRead'>;
export type EntryBody = Schema<'TimesheetEntryWrite'>;
export type BoardItem = Schema<'TimesheetBoardItem'>;

/** Sheets that were sent (D-109). One's own is opened here as well, a draft included. */
export const timesheetsApi = resourceApi<TimesheetItem, TimesheetRead, never, never>(
  '/timesheets',
  '-week_starts_on',
);

// One's own, which need no permission. One of them is read like anybody's.
const own = resourceApi<TimesheetItem, never, never, never>('/me/timesheets', '-week_starts_on');
export const ownTimesheetsApi = { list: own.list, get: timesheetsApi.get };

/** Who sent the sheet of a week, and who didn't. */
export const boardApi = resourceApi<BoardItem, never, never, never>(
  '/timesheet-board',
  'employee_code',
);

/** One's own week, by any of its days. Saving it goes through `sendOrKeep`, as that works without
 * a network. */
export const weekPath = (day: string) => `/me/timesheet-weeks/${encodeURIComponent(day)}`;

export async function fetchOwnWeek(day: string, signal?: AbortSignal): Promise<OwnWeek> {
  return (await apiClient.get<OwnWeek>(weekPath(day), { signal })).data;
}
