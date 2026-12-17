import { apiClient, resourceApi, type Schema } from '@/api';

export type LeaveType = Schema<'LeaveTypeRead'>;
export type LeaveTypeSummary = Schema<'LeaveTypeSummary'>;
export type LeavePolicy = Schema<'LeavePolicyRead'>;
export type LeaveSettings = Schema<'LeaveSettingsRead'>;

/** The kinds of leave (D-107), sorted by code like every set-up record. */
export const leaveTypesApi = resourceApi<
  LeaveType,
  LeaveType,
  Schema<'LeaveTypeCreate'>,
  Schema<'LeaveTypeUpdate'>
>('/leave-types', 'code');

/** The rules of a type, from one day to another. */
export const leavePoliciesApi = resourceApi<
  LeavePolicy,
  LeavePolicy,
  Schema<'LeavePolicyCreate'>,
  Schema<'LeavePolicyUpdate'>
>('/leave-policies', '-starts_on');

export const leaveSettingsApi = {
  async get(signal?: AbortSignal): Promise<LeaveSettings> {
    return (await apiClient.get<LeaveSettings>('/leave-settings', { signal })).data;
  },
  async replace(body: Schema<'LeaveSettingsUpdate'>): Promise<LeaveSettings> {
    return (await apiClient.put<LeaveSettings>('/leave-settings', body)).data;
  },
};
