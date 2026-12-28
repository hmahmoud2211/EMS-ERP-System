import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredChoice } from '@/validation/choices';

/** Where a role may apply (`AssignmentScope`): over one project it reaches that project alone
 * (D-139). */
export const ASSIGNMENT_PLACES = ['organization', 'branch', 'department', 'project'] as const;

/** `AssignmentCreate`, less the account: the role, and where it applies. */
export function createAssignRoleSchema(t: TFunction) {
  return z
    .object({
      role_id: requiredChoice(t),
      scope_type: z.enum(ASSIGNMENT_PLACES),
      scope_id: z.string().nullable(),
    })
    .superRefine((values, context) => {
      if (values.scope_type !== 'organization' && values.scope_id === null) {
        context.addIssue({ code: 'custom', path: ['scope_id'], message: t('validation.required') });
      }
    });
}

export type AssignRoleValues = z.infer<ReturnType<typeof createAssignRoleSchema>>;
