import type { TFunction } from 'i18next';
import { z } from 'zod';

import {
  optionalText,
  requiredText,
  requireOneName,
  systemCodeField,
  wholeNumber,
} from '@/validation/fields';

const MAX_DESCRIPTION = 1000;
const MAX_ORDER = 999;

const names = (t: TFunction) => ({ name_en: optionalText(t, 200), name_ar: optionalText(t, 200) });
const chosen = (t: TFunction) =>
  z
    .string()
    .nullable()
    .refine((id): boolean => id !== null, t('validation.required'));

/** `WorkflowDefinitionCreate` and `WorkflowDefinitionUpdate`. */
export function createWorkflowSchema(t: TFunction) {
  return z
    .object({
      code: systemCodeField(t),
      ...names(t),
      entity_type: requiredText(t, 255),
      cancellable_in_review: z.boolean(),
      active: z.boolean(),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type WorkflowValues = z.infer<ReturnType<typeof createWorkflowSchema>>;

/** `RequestTypeCreate` and `RequestTypeUpdate`; only a generic request has a form. */
export const createRequestTypeSchema = (generic: string) => (t: TFunction) =>
  z
    .object({
      code: systemCodeField(t),
      ...names(t),
      description_en: optionalText(t, MAX_DESCRIPTION),
      description_ar: optionalText(t, MAX_DESCRIPTION),
      entity_type: requiredText(t, 255),
      form_definition_id: z.string().nullable(),
      workflow_definition_id: chosen(t),
      /** None: everybody may ask for it. */
      department_id: z.string().nullable(),
      icon: z.string(),
      display_order: wholeNumber(t, 0, MAX_ORDER),
      active: z.boolean(),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'))
    .superRefine(({ entity_type, form_definition_id }, context) => {
      if (entity_type !== generic || form_definition_id !== null) return;
      const message = t('validation.required');
      context.addIssue({ code: 'custom', path: ['form_definition_id'], message });
    });
export type RequestTypeValues = z.infer<ReturnType<ReturnType<typeof createRequestTypeSchema>>>;
