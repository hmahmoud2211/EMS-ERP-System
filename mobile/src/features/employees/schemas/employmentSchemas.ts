import type { TFunction } from 'i18next';
import { z } from 'zod';

/** `EndEmploymentRequest`, less the version: the last day, on or after joining. */
export function createEndEmploymentSchema(t: TFunction) {
  return z.object({
    left_on: z
      .string()
      .nullable()
      .refine((day) => Boolean(day), t('validation.required')),
  });
}

export type EndEmploymentValues = z.infer<ReturnType<typeof createEndEmploymentSchema>>;
