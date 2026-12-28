import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredChoice, requireOrder } from '@/validation/choices';
import { codeField, optionalText, requiredText, requireOneName } from '@/validation/fields';

import { PRIORITIES, type ProjectStep, STEP_LOOKS } from '../constants/projectLooks';

// The API's limits (`app.modules.projects.schemas`), so most mistakes show before sending.
const NAME_MAX = 200;
const LOCATION_MAX = 300;
const DESCRIPTION_MAX = 4000;
const REASON_MAX = 1000;
const ROLE_MAX = 100;

/** A day the user picked, or none. */
const day = z.string().nullable();

const details = (t: TFunction) => ({
  description: optionalText(t, DESCRIPTION_MAX),
  category_id: requiredChoice(t),
  department_id: requiredChoice(t),
  branch_id: z.string().nullable(),
  manager_user_id: z.string().nullable(),
  location: optionalText(t, LOCATION_MAX),
  priority: z.enum(PRIORITIES),
  starts_on: day,
  due_on: day,
});

/** `ProjectUpdate`: its details, until it is closed or cancelled. */
export function createProjectSchema(t: TFunction) {
  return z
    .object({ name: requiredText(t, NAME_MAX), ...details(t) })
    .superRefine(requireOrder(t, 'starts_on', ['due_on']));
}
export type ProjectValues = z.infer<ReturnType<typeof createProjectSchema>>;

/** `ProjectCreate`: from a contract, which names it unless the user does, or without one. */
export function createStartSchema(t: TFunction) {
  return z
    .object({
      source: z.enum(['contract', 'none']),
      contract_id: z.string().nullable(),
      customer_id: z.string().nullable(),
      name: optionalText(t, NAME_MAX),
      ...details(t),
    })
    .superRefine(requireOrder(t, 'starts_on', ['due_on']))
    .superRefine((values, context) => {
      const missing = (path: string) =>
        context.addIssue({ code: 'custom', path: [path], message: t('validation.required') });
      if (values.source === 'contract' && values.contract_id === null) missing('contract_id');
      if (values.source === 'none' && values.name === '') missing('name');
    });
}
export type StartValues = z.infer<ReturnType<typeof createStartSchema>>;

/** The day a step happened on, and why, for the steps that ask for them. */
export function createStepSchema(t: TFunction, step: ProjectStep) {
  const look = STEP_LOOKS[step];
  return z.object({
    on: look.day ? requiredChoice(t) : day,
    reason: look.reason ? requiredText(t, REASON_MAX) : optionalText(t, REASON_MAX),
  });
}
export type StepValues = z.infer<ReturnType<typeof createStepSchema>>;

/** `ProjectMemberAdd` and `ProjectMemberUpdate`: who, and what they do in it. */
export function createMemberSchema(t: TFunction) {
  return z.object({ employee_id: requiredChoice(t), role: optionalText(t, ROLE_MAX) });
}
export type MemberValues = z.infer<ReturnType<typeof createMemberSchema>>;

/** `ProjectCategoryCreate` and `ProjectCategoryUpdate`. */
export function createCategorySchema(t: TFunction) {
  return z
    .object({
      code: codeField(t),
      name_en: optionalText(t, NAME_MAX),
      name_ar: optionalText(t, NAME_MAX),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type CategoryValues = z.infer<ReturnType<typeof createCategorySchema>>;
