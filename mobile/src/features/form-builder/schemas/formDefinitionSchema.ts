import type { TFunction } from 'i18next';
import { z } from 'zod';

import { optionalText, requireOneName, systemCodeField } from '@/validation/fields';

/** `FormDefinitionCreate` and `FormDefinitionUpdate`. */
export function createFormDefinitionSchema(t: TFunction) {
  return z
    .object({
      code: systemCodeField(t),
      name_en: optionalText(t, 200),
      name_ar: optionalText(t, 200),
      active: z.boolean(),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type FormDefinitionValues = z.infer<ReturnType<typeof createFormDefinitionSchema>>;
