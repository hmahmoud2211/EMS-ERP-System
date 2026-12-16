import { apiClient, resourceApi, type Schema } from '@/api';

export type ShiftRead = Schema<'ShiftRead'>;
export type ScheduleListItem = Schema<'WorkScheduleListItem'>;
export type ScheduleRead = Schema<'WorkScheduleRead'>;
export type ScheduledDay = Schema<'ScheduledDay'>;
export type ScheduleAssignment = Schema<'ScheduleAssignmentRead'>;
export type ShiftAssignment = Schema<'ShiftAssignmentRead'>;

/** The hours of one day (D-103), each sorted by code like every set-up record. */
export const shiftsApi = resourceApi<
  ShiftRead,
  ShiftRead,
  Schema<'ShiftCreate'>,
  Schema<'ShiftUpdate'>
>('/shifts', 'code');

/** A week, or a longer cycle, with a shift for each of its days. */
export const schedulesApi = resourceApi<
  ScheduleListItem,
  ScheduleRead,
  Schema<'WorkScheduleCreate'>,
  Schema<'WorkScheduleUpdate'>
>('/work-schedules', 'code');

/** Who works a schedule, and from when. */
export const scheduleAssignmentsApi = resourceApi<
  ScheduleAssignment,
  ScheduleAssignment,
  never,
  Schema<'ScheduleAssignmentUpdate'>
>('/schedule-assignments', '-starts_on');

/** Another shift than the schedule's, or days off, for some days. */
export const shiftAssignmentsApi = resourceApi<ShiftAssignment, ShiftAssignment, never, never>(
  '/shift-assignments',
  '-starts_on',
);

/** Gives a schedule to several employees at once: all of them, or none. */
export async function assignSchedule(
  body: Schema<'ScheduleAssignmentCreate'>,
  headers?: Record<string, string>,
): Promise<ScheduleAssignment[]> {
  const url = '/schedule-assignments';
  return (await apiClient.post<Schema<'ScheduleAssignmentList'>>(url, body, { headers })).data
    .items;
}

/** The same for another shift, or days off. */
export async function assignShift(
  body: Schema<'ShiftAssignmentCreate'>,
  headers: Record<string, string>,
): Promise<ShiftAssignment[]> {
  const url = '/shift-assignments';
  return (await apiClient.post<Schema<'ShiftAssignmentList'>>(url, body, { headers })).data.items;
}
