import type { MockAnswer } from '@tests/utils/mockTransport';

import type { AttendanceSettings } from '../api/attendanceApi';
import type { ScheduleAssignment, ScheduleRead, ShiftAssignment, ShiftRead } from '../api/setUpApi';
import { SARA } from './attendanceFixtures';

// Synthetic shifts and schedules (Rule §25), not a claim about anyone's working hours.
const STAMPS = { created_at: '2026-12-01T08:00:00Z', updated_at: '2026-12-01T08:00:00Z' };

export const DAY_SHIFT: ShiftRead = {
  id: 's-day',
  code: 'DAY',
  name_en: 'Day shift',
  name_ar: null,
  start_time: '08:00',
  end_time: '16:00',
  break_minutes: 30,
  duration_minutes: 480,
  ends_next_day: false,
  status: 'active',
  version: 1,
  ...STAMPS,
};
export const NIGHT_SHIFT: ShiftRead = {
  ...DAY_SHIFT,
  id: 's-night',
  code: 'NIGHT',
  name_en: 'Night shift',
  start_time: '20:00',
  end_time: '08:00',
  break_minutes: 0,
  duration_minutes: 720,
  ends_next_day: true,
};

const on = (day: number, shift = DAY_SHIFT) => ({ day, shift, work_mode: 'office' as const });

export const OFFICE_WEEK: ScheduleRead = {
  id: 'w-week',
  code: 'OFFICE',
  name_en: 'Office week',
  name_ar: null,
  cycle_days: 7,
  cycle_starts_on: null,
  timezone: null,
  follows_holidays: true,
  status: 'active',
  version: 3,
  days: [1, 2, 3, 4, 7].map((day) => on(day)),
  ...STAMPS,
};
export const ROTA: ScheduleRead = {
  ...OFFICE_WEEK,
  id: 'w-rota',
  code: 'ROTA',
  name_en: 'Two on, two off',
  cycle_days: 6,
  cycle_starts_on: '2026-12-01',
  timezone: 'Asia/Riyadh',
  follows_holidays: false,
  days: [on(1), on(2), on(3, NIGHT_SHIFT), on(4, NIGHT_SHIFT)],
};

export const GIVEN: ScheduleAssignment = {
  id: 'a-1',
  employee: SARA,
  work_schedule: ROTA,
  starts_on: '2026-12-01',
  ends_on: null,
  cycle_offset: 2,
  business_location: null,
  version: 4,
  ...STAMPS,
} as ScheduleAssignment;

export const COVER: ShiftAssignment = {
  id: 'sa-1',
  employee: SARA,
  shift: NIGHT_SHIFT,
  work_mode: 'office',
  starts_on: '2026-12-20',
  ends_on: '2026-12-21',
  business_location: null,
  version: 1,
  ...STAMPS,
} as ShiftAssignment;

export const SETTINGS = {
  late_grace_minutes: 10,
  early_leave_grace_minutes: 5,
  absences_from: null,
  correction_days: 30,
  offline_hours: 72,
  location_required: false,
} as AttendanceSettings;

export const ok = (data: unknown): MockAnswer => ({ status: 200, data });
export const created = (data: unknown): MockAnswer => ({ status: 201, data });
