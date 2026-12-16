import type { Schema } from '@/api';
import { toWholeNumber } from '@/validation/fields';

import type { AttendanceSettings } from '../api/attendanceApi';
import type { SettingsValues } from '../schemas/setUpSchemas';

export function toSettingsValues(settings: AttendanceSettings): SettingsValues {
  return {
    late_grace_minutes: String(settings.late_grace_minutes),
    early_leave_grace_minutes: String(settings.early_leave_grace_minutes),
    records_absences: settings.absences_from !== null,
    absences_from: settings.absences_from,
    correction_days: String(settings.correction_days),
    offline_hours: String(settings.offline_hours),
    location_required: settings.location_required,
  };
}

/** The API takes all of them each time. The schema has checked the numbers. */
export function toSettingsBody(values: SettingsValues): Schema<'AttendanceSettingsUpdate'> {
  const whole = (text: string) => toWholeNumber(text) ?? 0;
  return {
    late_grace_minutes: whole(values.late_grace_minutes),
    early_leave_grace_minutes: whole(values.early_leave_grace_minutes),
    absences_from: values.records_absences ? values.absences_from : null,
    correction_days: whole(values.correction_days),
    offline_hours: whole(values.offline_hours),
    location_required: values.location_required,
  };
}
