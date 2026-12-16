import type { TFunction } from 'i18next';
import { z } from 'zod';

import { codeField, optionalText, requireOneName } from '@/validation/fields';

import { SKILL_KINDS } from '../constants/choices';

const named = (t: TFunction) => ({
  code: codeField(t),
  name_en: optionalText(t, 200),
  name_ar: optionalText(t, 200),
});

/** `EmploymentTypeCreate` and `EmploymentTypeUpdate`. */
export function createEmploymentTypeSchema(t: TFunction) {
  return z
    .object({ ...named(t), requires_end_date: z.boolean() })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type EmploymentTypeValues = z.infer<ReturnType<typeof createEmploymentTypeSchema>>;

/** `SkillCreate` and `SkillUpdate`. */
export function createSkillSchema(t: TFunction) {
  return z
    .object({ ...named(t), kind: z.enum(SKILL_KINDS) })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type SkillValues = z.infer<ReturnType<typeof createSkillSchema>>;
