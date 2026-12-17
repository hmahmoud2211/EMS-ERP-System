import type { TFunction } from 'i18next';
import type { Path } from 'react-hook-form';
import { z } from 'zod';

import { requiredChoice } from '@/validation/choices';
import { durationFields, requireDuration } from '@/validation/duration';
import { requiredText } from '@/validation/fields';

export const MAX_STAYS = 10;
const MAX_REASON = 1000;

const stay = (t: TFunction) =>
  z.object({
    /** Clock times on the user's clock; their dates follow from them (`stayDates`). */
    check_in: requiredChoice(t),
    check_out: requiredChoice(t),
    work_mode: z.enum(['office', 'site', 'remote']),
    business_location_id: z.string().nullable(),
    /** Shown with it; the API needs only the id. */
    business_location_name: z.string(),
  });

/** What a day should have, in place of what was recorded. None at all: they weren't there. */
export function createCorrectionSchema(t: TFunction) {
  return z.object({
    stays: z.array(stay(t)).max(MAX_STAYS, t('validation.tooManyChoices', { max: MAX_STAYS })),
    reason: requiredText(t, MAX_REASON),
    request_type_id: z.string().nullable(),
  });
}
export type CorrectionValues = z.infer<ReturnType<typeof createCorrectionSchema>>;
export type StayValues = CorrectionValues['stays'][number];

const STAY_FIELDS = ['check_in', 'check_out', 'business_location_id'] as const;

/** The form's fields the API may name in its errors, once `correctionField` has renamed them. */
export const CORRECTION_API_NAMES: Path<CorrectionValues>[] = [
  'reason',
  'request_type_id',
  ...Array.from({ length: MAX_STAYS }, (_, index) =>
    STAY_FIELDS.map((field) => `stays.${index}.${field}` as const),
  ).flat(),
];

/** The form's field for one the API names. */
export function correctionField(name: string): string {
  return name.replace(/^(stays\.\d+\.check_(?:in|out))_at$/, '$1');
}

/** Overtime on a day that has passed or is to come. */
export function createOvertimeSchema(t: TFunction) {
  return z
    .object({
      work_date: requiredChoice(t),
      ...durationFields(t),
      reason: requiredText(t, MAX_REASON),
      request_type_id: z.string().nullable(),
    })
    .superRefine(requireDuration(t));
}
export type OvertimeValues = z.infer<ReturnType<typeof createOvertimeSchema>>;

export const OVERTIME_API_NAMES: Path<OvertimeValues>[] = [
  'work_date',
  'hours',
  'reason',
  'request_type_id',
];
