import type { TFunction } from 'i18next';
import { z } from 'zod';

// Projects arrive in Phase 4; until then a role applies to the organization, a branch, or a
// department (`AssignmentScope`).
export const ASSIGNMENT_PLACES = ['organization', 'branch', 'department'] as const;

/** `AssignmentCreate`, less the account: the role, and where it applies. */
export function createAssignRoleSchema(t: TFunction) {
  return z
    .object({
      // Not a type guard: the form's values and the schema's output keep one type.
      role_id: z
        .string()
        .nullable()
        .refine((id) => Boolean(id), t('validation.required')),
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
