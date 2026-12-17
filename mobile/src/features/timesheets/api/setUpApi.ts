import { apiClient, resourceApi, type Schema } from '@/api';

export type ActivityCode = Schema<'ActivityCodeRead'>;
export type ActivitySummary = Schema<'ActivityCodeSummary'>;
export type CostCenterSummary = Schema<'CostCenterSummary'>;
export type TimesheetSettings = Schema<'TimesheetSettingsRead'>;

/** What time can be spent on (D-109). Everybody reads the list, to fill in their week with. */
export const activityCodesApi = resourceApi<
  ActivityCode,
  ActivityCode,
  Schema<'ActivityCodeCreate'>,
  Schema<'ActivityCodeUpdate'>
>('/activity-codes', 'code');

export const timesheetSettingsApi = {
  async get(signal?: AbortSignal): Promise<TimesheetSettings> {
    return (await apiClient.get<TimesheetSettings>('/timesheet-settings', { signal })).data;
  },
  async replace(body: Schema<'TimesheetSettingsUpdate'>): Promise<TimesheetSettings> {
    return (await apiClient.put<TimesheetSettings>('/timesheet-settings', body)).data;
  },
};
