import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredChoice } from '@/validation/choices';

/** `EndEmploymentRequest`, less the version: the last day, on or after joining. */
export function createEndEmploymentSchema(t: TFunction) {
  return z.object({ left_on: requiredChoice(t) });
}

export type EndEmploymentValues = z.infer<ReturnType<typeof createEndEmploymentSchema>>;
