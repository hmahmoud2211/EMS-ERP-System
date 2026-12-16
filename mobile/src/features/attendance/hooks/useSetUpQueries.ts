import { useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';

import { ApiError, fetchAllPages, resourceQueries } from '@/api';
import { useRecordOption } from '@/hooks/useRecordOption';

import {
  scheduleAssignmentsApi,
  schedulesApi,
  shiftAssignmentsApi,
  shiftsApi,
} from '../api/setUpApi';
import { AFTER_ATTENDANCE_CHANGE } from './useAttendanceQueries';

export const shifts = resourceQueries('shifts', shiftsApi);
export const schedules = resourceQueries('work-schedules', schedulesApi);
export const scheduleAssignments = resourceQueries('schedule-assignments', scheduleAssignmentsApi);
export const shiftAssignments = resourceQueries('shift-assignments', shiftAssignmentsApi);

/** Who works what decides what their days are compared with. */
export const AFTER_PLAN_CHANGE = [
  shifts.keys.all,
  schedules.keys.all,
  scheduleAssignments.keys.all,
  shiftAssignments.keys.all,
  ...AFTER_ATTENDANCE_CHANGE,
];

const ACTIVE = { status: 'active' } as const;

/** The active shifts to pick from. */
export function useShiftSource() {
  const toOption = useRecordOption();
  return useMemo(() => shifts.source(toOption, ACTIVE), [toOption]);
}

/** The active work schedules to pick from. */
export function useScheduleSource() {
  const toOption = useRecordOption();
  return useMemo(() => schedules.source(toOption, ACTIVE), [toOption]);
}

/** One employee's schedule assignment, among the few they have: the API lists them, and names
 * none by itself. */
export function useScheduleAssignmentQuery(id: string, employeeId: string, enabled: boolean) {
  return useQuery({
    queryKey: scheduleAssignments.keys.detail(id),
    queryFn: async ({ signal }) => {
      const all = await fetchAllPages(
        (request) => scheduleAssignmentsApi.list('', request, { employee_id: employeeId }),
        signal,
      );
      const found = all.find((assignment) => assignment.id === id);
      if (!found) throw new ApiError({ kind: 'response', code: 'not_found', status: 404 });
      return found;
    },
    enabled: enabled && id !== '' && employeeId !== '',
  });
}
