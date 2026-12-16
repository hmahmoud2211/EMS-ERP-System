import type { TFunction } from 'i18next';
import { z } from 'zod';

import { addDays } from '@/utils/zonedTime';
import { requiredChoice, requireOrder } from '@/validation/choices';
import {
  codeField,
  optionalText,
  requireOneName,
  toWholeNumber,
  wholeNumber,
} from '@/validation/fields';

export const LONGEST_CYCLE = 112;
const LONGEST_BREAK = 720;
const LONGEST_SHIFT_CHANGE = 31;
const MOST_EMPLOYEES = 200;

const named = (t: TFunction) => ({
  code: codeField(t),
  name_en: optionalText(t, 200),
  name_ar: optionalText(t, 200),
});

/** `ShiftCreate` and `ShiftUpdate`. It ends on the next day unless it ends later than it starts. */
export function createShiftSchema(t: TFunction) {
  return z
    .object({
      ...named(t),
      start_time: requiredChoice(t),
      end_time: requiredChoice(t),
      /** Minutes; empty for none. */
      break_minutes: wholeNumber(t, 0, LONGEST_BREAK, { optional: true }),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type ShiftValues = z.infer<ReturnType<typeof createShiftSchema>>;

const scheduled = {
  works: z.boolean(),
  shift_id: z.string().nullable(),
  /** Shown with it; the API needs only the id. */
  shift_name: z.string(),
  work_mode: z.enum(['office', 'site', 'remote']),
};

/**
 * `WorkScheduleCreate` and `WorkScheduleUpdate`: a week, day by day, or a longer cycle as runs of
 * days that are alike, such as four days on and four off.
 */
export function createScheduleSchema(t: TFunction) {
  return z
    .object({
      ...named(t),
      kind: z.enum(['weekly', 'cycle']),
      /** ISO: Monday is 1, Sunday is 7. */
      week: z.array(z.object({ ...scheduled, weekday: z.number() })),
      runs: z.array(z.object({ ...scheduled, length: wholeNumber(t, 1, LONGEST_CYCLE) })),
      cycle_starts_on: z.string().nullable(),
      /** Empty for the one of each employee's work calendar. */
      timezone: optionalText(t, 64),
      follows_holidays: z.boolean(),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'))
    .superRefine((values, context) => {
      const issue = (path: (string | number)[], message: string) =>
        context.addIssue({ code: 'custom', path, message });
      const cycle = values.kind === 'cycle';
      const part = cycle ? 'runs' : 'week';
      const days = values[part];
      days.forEach((day, index) => {
        if (day.works && day.shift_id === null) {
          issue([part, index, 'shift_id'], t('validation.required'));
        }
      });
      if (!days.some((day) => day.works)) issue([part], t('attendance.schedules.noDays'));
      if (!cycle) return;
      if (values.cycle_starts_on === null) issue(['cycle_starts_on'], t('validation.required'));
      const total = values.runs.reduce((sum, run) => sum + (toWholeNumber(run.length) ?? 0), 0);
      if (total > LONGEST_CYCLE) {
        issue([part], t('attendance.schedules.tooLong', { max: LONGEST_CYCLE }));
      }
    });
}
export type ScheduleValues = z.infer<ReturnType<typeof createScheduleSchema>>;
export type ScheduledRun = ScheduleValues['runs'][number];

const person = z.object({
  id: z.string(),
  label: z.string(),
  description: z.string().optional(),
});
const people = (t: TFunction) =>
  z
    .array(person)
    .min(1, t('validation.required'))
    .max(MOST_EMPLOYEES, t('validation.tooManyChoices', { max: MOST_EMPLOYEES }));

/** `ScheduleAssignmentUpdate`: one employee's, who stays the same. */
export function createAssignmentUpdateSchema(t: TFunction) {
  return z
    .object({
      employees: z.array(person),
      work_schedule_id: requiredChoice(t),
      starts_on: requiredChoice(t),
      /** None: for good. */
      ends_on: z.string().nullable(),
      /** How many days ahead of the schedule's own cycle, such as for another crew. */
      cycle_offset: wholeNumber(t, 0, LONGEST_CYCLE - 1, { optional: true }),
      business_location_id: z.string().nullable(),
    })
    .superRefine(requireOrder(t, 'starts_on', ['ends_on']));
}
export type AssignmentValues = z.infer<ReturnType<typeof createAssignmentUpdateSchema>>;

/** `ScheduleAssignmentCreate`: who works a schedule, and from when. */
export function createAssignmentSchema(t: TFunction) {
  return createAssignmentUpdateSchema(t).safeExtend({ employees: people(t) });
}

/** Another shift than the schedule's, or days off, for at most 31 days. */
export function createShiftAssignmentSchema(t: TFunction) {
  return z
    .object({
      employees: people(t),
      kind: z.enum(['shift', 'off']),
      shift_id: z.string().nullable(),
      work_mode: z.enum(['office', 'site', 'remote']),
      starts_on: requiredChoice(t),
      /** None: the same day. */
      ends_on: z.string().nullable(),
      business_location_id: z.string().nullable(),
    })
    .superRefine(requireOrder(t, 'starts_on', ['ends_on']))
    .superRefine(({ kind, shift_id: shift, starts_on: start, ends_on: end }, context) => {
      const issue = (path: string, message: string) =>
        context.addIssue({ code: 'custom', path: [path], message });
      if (kind === 'shift' && shift === null) issue('shift_id', t('validation.required'));
      if (start && end && end >= addDays(start, LONGEST_SHIFT_CHANGE)) {
        issue('ends_on', t('attendance.assignments.tooLong', { max: LONGEST_SHIFT_CHANGE }));
      }
    });
}
export type ShiftAssignmentValues = z.infer<ReturnType<typeof createShiftAssignmentSchema>>;

/** `AttendanceSettingsUpdate`. */
export function createSettingsSchema(t: TFunction) {
  return z
    .object({
      late_grace_minutes: wholeNumber(t, 0, 240),
      early_leave_grace_minutes: wholeNumber(t, 0, 240),
      records_absences: z.boolean(),
      absences_from: z.string().nullable(),
      correction_days: wholeNumber(t, 1, 366),
      offline_hours: wholeNumber(t, 1, 336),
      location_required: z.boolean(),
    })
    .superRefine((values, context) => {
      if (!values.records_absences || values.absences_from !== null) return;
      const message = t('validation.required');
      context.addIssue({ code: 'custom', path: ['absences_from'], message });
    });
}
export type SettingsValues = z.infer<ReturnType<typeof createSettingsSchema>>;
