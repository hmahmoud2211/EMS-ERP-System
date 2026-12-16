import { toWholeNumber } from '@/validation/fields';

import type { ScheduleAssignment } from '../api/setUpApi';
import type { AssignmentValues, ShiftAssignmentValues } from '../schemas/setUpSchemas';

export function toAssignmentValues(assignment: ScheduleAssignment): AssignmentValues {
  return {
    employees: [],
    work_schedule_id: assignment.work_schedule.id,
    starts_on: assignment.starts_on,
    ends_on: assignment.ends_on,
    cycle_offset: assignment.cycle_offset === 0 ? '' : String(assignment.cycle_offset),
    business_location_id: assignment.business_location?.id ?? null,
  };
}

export function toAssignmentBody(values: AssignmentValues) {
  return {
    employee_ids: values.employees.map(({ id }) => id),
    // The schema has checked the schedule and the first day.
    work_schedule_id: values.work_schedule_id ?? '',
    starts_on: values.starts_on ?? '',
    ends_on: values.ends_on,
    cycle_offset: toWholeNumber(values.cycle_offset) ?? 0,
    business_location_id: values.business_location_id,
  };
}

/** Days off are worked nowhere, and remote work is at no location. */
export function toShiftAssignmentBody(values: ShiftAssignmentValues) {
  const off = values.kind === 'off';
  const start = values.starts_on ?? '';
  return {
    employee_ids: values.employees.map(({ id }) => id),
    shift_id: off ? null : values.shift_id,
    work_mode: off ? null : values.work_mode,
    starts_on: start,
    ends_on: values.ends_on ?? start,
    business_location_id: off || values.work_mode === 'remote' ? null : values.business_location_id,
  };
}
