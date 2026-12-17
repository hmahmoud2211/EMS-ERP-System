import { useQuery } from '@tanstack/react-query';

import { fetchAllPages, resourceQueries } from '@/api';
import { AFTER_APPROVAL_ACTION } from '@/features/approvals';
import { KEPT_OFFLINE } from '@/offline';

import { activityCodesApi, timesheetSettingsApi } from '../api/setUpApi';
import { boardApi, fetchOwnWeek, ownTimesheetsApi, timesheetsApi } from '../api/timesheetsApi';

export const VIEW = 'timesheets.view';
export const MANAGE_ACTIVITIES = 'timesheets.activities.manage';
export const TIMESHEET = 'timesheets.timesheet';

export const weekKeys = {
  all: ['timesheet-weeks'] as const,
  one: (day: string) => ['timesheet-weeks', day] as const,
};
export const timesheets = resourceQueries('timesheets', timesheetsApi);
export const ownTimesheets = resourceQueries('own-timesheets', ownTimesheetsApi);
export const board = resourceQueries('timesheet-board', boardApi, { counted: true });
export const activityCodes = resourceQueries('activity-codes', activityCodesApi);
export const timesheetSettingsKey = ['timesheet-settings'] as const;

/** Everything that shows a sheet of one's own, once its entries were saved. */
export const AFTER_WEEK_CHANGE = [weekKeys.all, ownTimesheets.keys.all, timesheets.keys.all];

/** What sending, withdrawing, or opening a sheet again touches. */
export const AFTER_SHEET_CHANGE = [
  ...AFTER_WEEK_CHANGE,
  board.keys.all,
  timesheetSettingsKey,
  ...AFTER_APPROVAL_ACTION,
];

/** The week a day is in, as the API has it. Kept on the device, to fill in without a network;
 * `useOwnWeek` adds what isn't sent yet. */
export function useOwnWeekQuery(day: string, enabled: boolean) {
  return useQuery({
    queryKey: weekKeys.one(day),
    queryFn: ({ signal }) => fetchOwnWeek(day, signal),
    enabled: enabled && day !== '',
    ...KEPT_OFFLINE,
  });
}

/** The activities to choose from, all of them: kept on the device too. */
export function useActivityChoicesQuery(enabled: boolean) {
  return useQuery({
    queryKey: [...activityCodes.keys.all, 'choices'],
    queryFn: ({ signal }) =>
      fetchAllPages(
        (request) => activityCodesApi.list('', request, { limit: 100, status: 'active' }),
        signal,
      ),
    enabled,
    ...KEPT_OFFLINE,
  });
}

export function useTimesheetSettingsQuery(enabled: boolean) {
  return useQuery({
    queryKey: timesheetSettingsKey,
    queryFn: ({ signal }) => timesheetSettingsApi.get(signal),
    enabled,
  });
}
