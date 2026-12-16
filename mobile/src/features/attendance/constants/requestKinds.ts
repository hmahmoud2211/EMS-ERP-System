import { ROUTES } from '@/config/routes';

/**
 * The two things an employee asks for about a day (D-104): the same list, page, and way through
 * the approval engine, whatever is asked.
 */
export const REQUEST_KINDS = {
  corrections: {
    entityType: 'attendance.correction',
    param: 'correctionId',
    list: ROUTES.attendanceCorrections,
    open: ROUTES.attendanceCorrection,
    create: ROUTES.newAttendanceCorrection,
    edit: ROUTES.editAttendanceCorrection,
    icon: 'pencil-outline',
  },
  overtime: {
    entityType: 'attendance.overtime_request',
    param: 'overtimeId',
    list: ROUTES.overtimeRequests,
    open: ROUTES.overtimeRequest,
    create: ROUTES.newOvertimeRequest,
    edit: ROUTES.editOvertimeRequest,
    icon: 'timer-plus-outline',
  },
} as const;

export type RequestKind = keyof typeof REQUEST_KINDS;
