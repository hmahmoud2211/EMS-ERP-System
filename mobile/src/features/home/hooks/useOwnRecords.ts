import { useHasAttendance } from '@/features/attendance';
import { useHasLeave } from '@/features/leave';
import { useHasTimesheets } from '@/features/timesheets';
import { usePermissions } from '@/permissions';

import type { OwnRecords } from '../utils/widgetAccess';

/** Which records of their own work the user has: none for an account that is no employee's. The
 * answers are those that the widgets show, so nothing more is asked for. */
export function useOwnRecords(): OwnRecords {
  const { moduleOn } = usePermissions();
  return {
    attendance: useHasAttendance(moduleOn('attendance')),
    leave: useHasLeave(moduleOn('leave')),
    timesheets: useHasTimesheets(moduleOn('timesheets')),
  };
}
