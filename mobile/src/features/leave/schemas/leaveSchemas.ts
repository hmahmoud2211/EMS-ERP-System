import type { TFunction } from 'i18next';
import type { Path } from 'react-hook-form';
import { z } from 'zod';

import { compareDecimals, normalDecimal } from '@/components';
import { requiredChoice, requireOrder } from '@/validation/choices';
import { isDecimal, isPositiveDecimal } from '@/validation/decimals';
import { optionalText, requiredText } from '@/validation/fields';
import { uploadedFiles } from '@/validation/uploads';

import { DAY_PARTS } from '../utils/leaveDays';

export const MAX_REASON = 1000;
/** The API's most papers of one leave, and most days of anything. */
export const MAX_DOCUMENTS = 10;
export const MAX_DAYS = 366;

const span = (t: TFunction) => ({
  leave_type_id: requiredChoice(t),
  starts_on: requiredChoice(t),
  ends_on: requiredChoice(t),
  /** For a leave of one day: all of it, or which half. */
  day_part: z.enum(DAY_PARTS),
  /** For one of several days: whether the first and the last are halves. */
  starts_midday: z.boolean(),
  ends_midday: z.boolean(),
  documents: uploadedFiles(t),
});

/** Leave that an employee asks for. */
export function createLeaveSchema(t: TFunction) {
  return z
    .object({
      ...span(t),
      reason: optionalText(t, MAX_REASON),
      request_type_id: z.string().nullable(),
    })
    .superRefine(requireOrder(t, 'starts_on', ['ends_on']));
}
export type LeaveValues = z.infer<ReturnType<typeof createLeaveSchema>>;
/** What both forms ask: which leave, and when. */
export type SpanValues = Pick<
  LeaveValues,
  'leave_type_id' | 'starts_on' | 'ends_on' | 'day_part' | 'starts_midday' | 'ends_midday'
>;

/** Leave that HR enters for somebody. */
export function createEntrySchema(t: TFunction) {
  return z
    .object({
      ...span(t),
      employee_id: requiredChoice(t),
      reason: requiredText(t, MAX_REASON),
    })
    .superRefine(requireOrder(t, 'starts_on', ['ends_on']));
}
export type EntryValues = z.infer<ReturnType<typeof createEntrySchema>>;

export const LEAVE_API_NAMES: Path<LeaveValues>[] = [
  'leave_type_id',
  'starts_on',
  'ends_on',
  'reason',
  'documents',
  'request_type_id',
];
export const ENTRY_API_NAMES: Path<EntryValues>[] = [
  'employee_id',
  'leave_type_id',
  'starts_on',
  'ends_on',
  'reason',
  'documents',
];

/** The form's field for one the API names. */
export function leaveField(name: string): string {
  return name.startsWith('file_ids') ? 'documents' : name;
}

/** A certificate that came later. */
export function createDocumentsSchema(t: TFunction) {
  return z.object({ documents: uploadedFiles(t, { required: true }) });
}
export type DocumentsValues = z.infer<ReturnType<typeof createDocumentsSchema>>;

const DAYS = { whole: 3, decimals: 2 };

/** A number of days as typed, to the hundredth, up to a year of them; `zero` lets none be one. */
export function isDays(text: string, { zero = false } = {}): boolean {
  const decimal = zero ? isDecimal : isPositiveDecimal;
  return decimal(text, DAYS) && compareDecimals(normalDecimal(text), `${MAX_DAYS}`) !== 1;
}

/** Days given to a balance, or taken from it. */
export function createAdjustmentSchema(t: TFunction) {
  return z.object({
    leave_type_id: requiredChoice(t),
    effective_on: requiredChoice(t),
    direction: z.enum(['give', 'take']),
    days: z.string().refine((text) => isDays(text), t('leave.validation.days', { max: MAX_DAYS })),
    reason: requiredText(t, MAX_REASON),
  });
}
export type AdjustmentValues = z.infer<ReturnType<typeof createAdjustmentSchema>>;
export const ADJUSTMENT_API_NAMES: Path<AdjustmentValues>[] = [
  'leave_type_id',
  'effective_on',
  'days',
  'reason',
];
