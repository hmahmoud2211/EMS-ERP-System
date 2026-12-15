import type { TFunction } from 'i18next';
import { z } from 'zod';

import {
  codeField,
  emailField,
  optionalText,
  phoneField,
  requireOneName,
} from '@/validation/fields';

/** A choice the form can't be sent without; not a type guard, so values and output match. */
function requiredChoice(t: TFunction) {
  return z
    .string()
    .nullable()
    .refine((value) => Boolean(value), t('validation.required'));
}

/** `EmployeeCreate` and `EmployeeUpdate`: the record, its placement, and its joining day. */
export function createEmployeeSchema(t: TFunction) {
  return z
    .object({
      employee_code: codeField(t),
      full_name_en: optionalText(t, 200),
      full_name_ar: optionalText(t, 200),
      work_email: emailField(t, { required: false }),
      work_phone: phoneField(t),
      branch_id: requiredChoice(t),
      department_id: requiredChoice(t),
      team_id: z.string().nullable(),
      job_position_id: z.string().nullable(),
      manager_employee_id: z.string().nullable(),
      user_id: z.string().nullable(),
      is_department_head: z.boolean(),
      is_team_lead: z.boolean(),
      joined_on: requiredChoice(t),
    })
    .superRefine(requireOneName(t, 'full_name_en', 'full_name_ar'));
}

export type EmployeeValues = z.infer<ReturnType<typeof createEmployeeSchema>>;
