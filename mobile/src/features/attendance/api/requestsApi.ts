import { apiClient, resourceApi, type Schema } from '@/api';

export type CorrectionListItem = Schema<'AttendanceCorrectionListItem'>;
export type CorrectionRead = Schema<'AttendanceCorrectionRead'>;
export type CorrectedStay = Schema<'CorrectedStay'>;
export type OvertimeListItem = Schema<'OvertimeRequestListItem'>;
export type OvertimeRead = Schema<'OvertimeRequestRead'>;
export type RequestStatus = Schema<'InstanceStatus'>;

/** Corrections of a day, and what HR entered (D-104). */
export const correctionsApi = resourceApi<
  CorrectionListItem,
  CorrectionRead,
  Schema<'AttendanceCorrectionCreate'>,
  never
>('/attendance-corrections', '-created_at');

export const overtimeApi = resourceApi<
  OvertimeListItem,
  OvertimeRead,
  Schema<'OvertimeRequestCreate'>,
  never
>('/overtime-requests', '-created_at');

// One's own, which need no permission. One of them is read like anybody's.
const ownCorrections = resourceApi<CorrectionListItem, never, never, never>(
  '/me/attendance-corrections',
  '-created_at',
);
const ownOvertime = resourceApi<OvertimeListItem, never, never, never>(
  '/me/overtime-requests',
  '-created_at',
);
export const ownCorrectionsApi = { list: ownCorrections.list, get: correctionsApi.get };
export const ownOvertimeApi = { list: ownOvertime.list, get: overtimeApi.get };

/** Attendance entered for somebody else: it counts at once, and is kept as a correction. */
export async function enterAttendance(
  body: Schema<'AttendanceEntryCreate'>,
  headers: Record<string, string>,
): Promise<CorrectionRead> {
  return (await apiClient.post<CorrectionRead>('/attendance-entries', body, { headers })).data;
}
