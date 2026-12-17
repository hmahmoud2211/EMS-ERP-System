import type { TFunction } from 'i18next';
import type { Path } from 'react-hook-form';
import { z } from 'zod';

import { requiredChoice } from '@/validation/choices';
import { durationFields, requireDuration } from '@/validation/duration';
import { codeField, optionalText, requireOneName } from '@/validation/fields';

const MAX_NOTE = 500;
const MAX_NAME = 200;
/** The longest reason for opening a sheet again. */
export const MAX_REASON = 1000;

/** Some time of a day, and what it went into (D-109). */
export function createEntrySchema(t: TFunction) {
  return z
    .object({
      work_date: requiredChoice(t),
      activity_code_id: requiredChoice(t),
      ...durationFields(t),
      /** None: the employee's own department's. */
      cost_center_id: z.string().nullable(),
      /** Shown with it; the API needs only the id. */
      cost_center_name: z.string(),
      note: optionalText(t, MAX_NOTE),
    })
    .superRefine(requireDuration(t));
}
export type EntryValues = z.infer<ReturnType<typeof createEntrySchema>>;

export const ENTRY_API_NAMES: Path<EntryValues>[] = [
  'work_date',
  'activity_code_id',
  'hours',
  'cost_center_id',
  'note',
];

export function createActivitySchema(t: TFunction) {
  return z
    .object({
      code: codeField(t),
      name_en: optionalText(t, MAX_NAME),
      name_ar: optionalText(t, MAX_NAME),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type ActivityValues = z.infer<ReturnType<typeof createActivitySchema>>;

export function createTimesheetSettingsSchema() {
  return z.object({ week_start: z.string() });
}
export type TimesheetSettingsValues = z.infer<ReturnType<typeof createTimesheetSettingsSchema>>;
