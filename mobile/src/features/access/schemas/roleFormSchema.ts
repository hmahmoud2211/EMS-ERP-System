import type { TFunction } from 'i18next';
import { z } from 'zod';

import { optionalText, requireOneName } from '@/validation/fields';

export const ACCOUNT_TYPES = [
  'internal',
  'external_customer',
  'external_supplier',
  'service',
] as const;

// `RoleCode`: lowercase, as permissions' own codes are.
const ROLE_CODE = /^[a-z][a-z0-9_]{1,59}$/;

/**
 * `RoleCreate`, or `RoleUpdate` when editing: then the code and the account type, which never
 * change, are neither checked nor sent. The permissions have their own screen.
 */
function createRoleFormSchema(mode: 'new' | 'edit') {
  return (t: TFunction) =>
    z
      .object({
        code:
          mode === 'new'
            ? z.string().trim().regex(ROLE_CODE, t('access.role.codeInvalid'))
            : z.string(),
        name_en: optionalText(t, 200),
        name_ar: optionalText(t, 200),
        requires_mfa: z.boolean(),
        user_type: z.enum(ACCOUNT_TYPES),
      })
      .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}

export const NEW_ROLE_SCHEMA = createRoleFormSchema('new');
export const EDIT_ROLE_SCHEMA = createRoleFormSchema('edit');

export type RoleFormValues = z.infer<ReturnType<typeof NEW_ROLE_SCHEMA>>;
