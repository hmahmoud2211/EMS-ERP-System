import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredChoice, requiredOneOf } from '@/validation/choices';
import { optionalText, wholeNumber } from '@/validation/fields';
import { uploadedFiles } from '@/validation/uploads';

import { CATEGORIES } from '../utils/categories';

/** The longest note about what came of an order. */
export const MAX_NOTE = 2000;
const MAX_TARGET_DAYS = 365;

/** Which requests are a service, and who does it (D-111). */
export function createServiceSchema(t: TFunction) {
  return z.object({
    request_type_id: requiredChoice(t),
    category: requiredOneOf(t, CATEGORIES),
    department_id: requiredChoice(t),
    /** None promises no date. */
    target_days: wholeNumber(t, 0, MAX_TARGET_DAYS, { optional: true }),
    active: z.boolean(),
  });
}
export type ServiceValues = z.infer<ReturnType<typeof createServiceSchema>>;

/** What came of an order: both may stay empty, as with a laptop that was handed over. */
export function createCompleteSchema(t: TFunction) {
  return z.object({ note: optionalText(t, MAX_NOTE), files: uploadedFiles(t) });
}
export type CompleteValues = z.infer<ReturnType<typeof createCompleteSchema>>;
