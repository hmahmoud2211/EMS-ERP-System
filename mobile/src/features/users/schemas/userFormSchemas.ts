import type { TFunction } from 'i18next';
import { z } from 'zod';

import { emailField, phoneField, requiredText } from '@/validation/fields';

export const LOCALE_CHOICES = ['default', 'en', 'ar'] as const;

function accountFields(t: TFunction) {
  return {
    email: emailField(t),
    display_name: requiredText(t, 200),
    phone: phoneField(t),
    // `default`: the organization's language (the API's null).
    preferred_locale: z.enum(LOCALE_CHOICES),
  };
}

/**
 * `UserCreate`, or `UserUpdate` when editing: then the password fields are neither shown nor
 * sent, and the user's own time zone stays theirs to set (D-083).
 */
function createUserFormSchema(mode: 'new' | 'edit') {
  return (t: TFunction) =>
    z.object({
      ...accountFields(t),
      password:
        mode === 'new'
          ? z
              .string()
              .min(10, t('validation.tooShort', { min: 10 }))
              .max(128, t('validation.tooLong', { max: 128 }))
          : z.string(),
      must_change_password: z.boolean(),
    });
}

export const NEW_USER_SCHEMA = createUserFormSchema('new');
export const EDIT_USER_SCHEMA = createUserFormSchema('edit');

/** `SuspendUserRequest`. */
export function createSuspendSchema(t: TFunction) {
  return z.object({ reason: requiredText(t, 500) });
}

export type UserFormValues = z.infer<ReturnType<typeof NEW_USER_SCHEMA>>;
export type SuspendValues = z.infer<ReturnType<typeof createSuspendSchema>>;
