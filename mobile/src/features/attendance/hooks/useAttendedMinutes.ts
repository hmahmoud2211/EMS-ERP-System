import { useMemo } from 'react';

import { usePermissions } from '@/permissions';

import { useAttendanceDaysQuery } from './useAttendanceQueries';

/**
 * How long somebody was at work on each day of a period, by date, for another module to show
 * beside its own figures: the user's own days (`null`), or an employee's for whoever may see them.
 * Empty without the module, the grant, or an answer.
 */
export function useAttendedMinutes(
  employeeId: string | null | undefined,
  first: string,
  last: string,
): ReadonlyMap<string, number> {
  const { can, moduleOn } = usePermissions();
  const mayRead = employeeId === null || (employeeId !== undefined && can('attendance.view'));
  const { data } = useAttendanceDaysQuery(
    employeeId ?? null,
    first,
    last,
    moduleOn('attendance') && mayRead && first !== '',
  );
  return useMemo(() => {
    const minutes = new Map<string, number>();
    for (const { date, attendance } of data?.days ?? []) {
      if (attendance && attendance.worked_minutes > 0) minutes.set(date, attendance.worked_minutes);
    }
    return minutes;
  }, [data]);
}
