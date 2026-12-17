import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import type { MockAnswer } from '@tests/utils/mockTransport';

import type {
  AttendanceDay,
  AttendanceNow,
  BoardItem,
  EmployeeSummary,
  ReportItem,
  Stay,
} from '../api/attendanceApi';
import type { CorrectionRead, OvertimeRead } from '../api/requestsApi';

// A synthetic team's attendance (Rule §25), read in Cairo on Wednesday 16 December 2026 at 11:00.
export const NOW = new Date('2026-12-16T09:00:00Z');
export const TODAY = '2026-12-16';
export const YESTERDAY = '2026-12-15';

export const ME: EmployeeSummary = {
  id: 'e-me',
  employee_code: 'EMP-0001',
  full_name_en: 'Test User (synthetic)',
  full_name_ar: null,
};
export const SARA: EmployeeSummary = {
  id: 'e-sara',
  employee_code: 'EMP-0002',
  full_name_en: 'Sara (synthetic)',
  full_name_ar: null,
};

export const MANAGER_GRANTS = {
  'attendance.view': 'organization',
  'attendance.schedules.manage': 'organization',
  'attendance.records.manage': 'organization',
  'attendance.policies.manage': 'organization',
  'employees.directory.view': 'organization',
  'organizations.view': 'organization',
  'organizations.locations.manage': 'organization',
};

/** Somebody in Cairo with these grants; with none, an employee who only has their own days. */
export function worker(
  permissions: Record<string, string> = {},
  flags: Record<string, boolean> = {},
): MockAnswer {
  const modules = ['attendance', 'approvals', 'employees', 'organizations'];
  return {
    status: 200,
    data: syntheticBootstrap({
      permissions: { 'approvals.requests.create': 'own', ...permissions },
      modules,
      feature_flags: {
        ...Object.fromEntries(modules.map((id) => [`module.${id}`, true])),
        ...flags,
      },
      user: syntheticUser({ timezone: 'Africa/Cairo' }),
    }),
  };
}

const SHIFT = {
  id: 's-day',
  code: 'DAY',
  name_en: 'Day shift (synthetic)',
  name_ar: null,
  start_time: '08:00',
  end_time: '16:00',
  break_minutes: 30,
};

/** A day planned from eight to four in Cairo, with nothing recorded. */
export function plannedDay(date: string, overrides: Partial<AttendanceDay> = {}): AttendanceDay {
  return {
    date,
    kind: 'working',
    source: 'schedule',
    work: {
      start_time: '08:00',
      end_time: '16:00',
      timezone: 'Africa/Cairo',
      starts_at: `${date}T06:00:00Z`,
      ends_at: `${date}T14:00:00Z`,
      break_minutes: 30,
      work_mode: 'office',
      business_location: null,
      shift: SHIFT,
    },
    holiday: null,
    time_off: null,
    attendance: null,
    ...overrides,
  };
}

export function syntheticStay(
  checkIn: string,
  checkOut: string | null,
  overrides: Partial<Stay> = {},
): Stay {
  return {
    id: `stay-${checkIn}`,
    check_in_at: checkIn,
    check_out_at: checkOut,
    check_in_received_at: checkIn,
    check_out_received_at: checkOut,
    check_in_method: 'mobile',
    check_out_method: checkOut ? 'mobile' : null,
    work_mode: 'office',
    business_location: null,
    check_in_place: null,
    check_out_place: null,
    check_in_distance_meters: null,
    check_out_distance_meters: null,
    ...overrides,
  };
}

/** That day as it was recorded. */
export function recordedDay(
  date: string,
  attendance: Partial<NonNullable<AttendanceDay['attendance']>>,
  overrides: Partial<AttendanceDay> = {},
): AttendanceDay {
  return plannedDay(date, {
    attendance: {
      status: 'present',
      is_closed: true,
      worked_minutes: 0,
      late_minutes: 0,
      early_leave_minutes: 0,
      extra_minutes: 0,
      overtime_minutes: 0,
      stays: [],
      ...attendance,
    },
    ...overrides,
  });
}

/** Yesterday: twenty minutes late, and an hour beyond the plan. */
export const LATE_DAY = recordedDay(YESTERDAY, {
  worked_minutes: 490,
  late_minutes: 20,
  extra_minutes: 60,
  stays: [syntheticStay(`${YESTERDAY}T06:20:00Z`, `${YESTERDAY}T15:00:00Z`)],
});

export function now(overrides: Partial<AttendanceNow> = {}): AttendanceNow {
  return {
    day: plannedDay(TODAY),
    open_stay: null,
    can_check_in: true,
    location_check: 'off',
    ...overrides,
  };
}

/** Checked in this morning at five past eight. */
export const CHECKED_IN = now({
  open_stay: syntheticStay(`${TODAY}T06:05:00Z`, null),
  can_check_in: false,
});

export const days = (employee: EmployeeSummary, ...each: AttendanceDay[]): MockAnswer => ({
  status: 200,
  data: { employee, days: each },
});

export const BOARD: BoardItem[] = [
  { employee: ME, day: plannedDay(TODAY) },
  {
    employee: SARA,
    day: recordedDay(TODAY, {
      status: 'open',
      is_closed: false,
      late_minutes: 15,
      stays: [syntheticStay(`${TODAY}T06:15:00Z`, null)],
    }),
  },
];

export const REPORT: ReportItem[] = [
  {
    employee: SARA,
    planned_days: 12,
    planned_minutes: 5400,
    attended_days: 10,
    absent_days: 1,
    leave_days: '1.5',
    incomplete_days: 0,
    unrecorded_days: 1,
    worked_minutes: 4530,
    late_days: 2,
    late_minutes: 35,
    early_leave_days: 0,
    early_leave_minutes: 0,
    extra_minutes: 90,
    overtime_minutes: 60,
  },
];

const APPROVAL = {
  workflow_instance_id: 'inst-1',
  status: 'in_review',
  current_step_order: 1,
  submitted_at: '2026-12-16T08:00:00Z',
  completed_at: null,
} as const;

/** The user's own correction of yesterday: there from eight to five. */
export const CORRECTION: CorrectionRead = {
  id: 'c-1',
  employee: ME,
  work_date: YESTERDAY,
  reason: 'The phone was empty',
  status: 'in_review',
  decided_at: null,
  version: 2,
  created_at: '2026-12-16T08:00:00Z',
  updated_at: '2026-12-16T08:00:00Z',
  number: 'COR-2026-0001',
  origin: 'request',
  stays: [
    {
      check_in_at: `${YESTERDAY}T06:00:00Z`,
      check_out_at: `${YESTERDAY}T15:00:00Z`,
      work_mode: 'office',
      business_location: null,
    },
  ],
  day: LATE_DAY,
  replaced_stays: [],
  approval: APPROVAL,
};

/** And their overtime of that day. */
export const OVERTIME: OvertimeRead = {
  id: 'o-1',
  employee: ME,
  work_date: YESTERDAY,
  reason: 'Commissioning',
  status: 'in_review',
  decided_at: null,
  version: 1,
  created_at: '2026-12-16T08:00:00Z',
  updated_at: '2026-12-16T08:00:00Z',
  number: 'OVT-2026-0001',
  minutes: 60,
  day: LATE_DAY,
  approval: APPROVAL,
};
