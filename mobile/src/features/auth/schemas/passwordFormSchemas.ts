import type { TFunction } from 'i18next';
import { z } from 'zod';

// The API's floor and ceiling (`PasswordResetConfirm`, `PasswordChangeRequest`). An
// organization's policy may ask for more; the API says what, on the field (D-082).
export const PASSWORD_MIN_LENGTH = 10;
const MAX_LENGTH = 128;

// Field names are the API's, so its field errors land on them (`applyApiFieldErrors`).
function newPasswordFields(t: TFunction) {
  return {
    new_password: z
      .string()
      .min(PASSWORD_MIN_LENGTH, t('auth.password.tooShort', { min: PASSWORD_MIN_LENGTH }))
      .max(MAX_LENGTH, t('validation.tooLong', { max: MAX_LENGTH })),
    confirm_password: z.string().min(1, t('auth.password.confirmRequired')),
  };
}

const confirms = (values: { new_password: string; confirm_password: string }) =>
  values.new_password === values.confirm_password;

const mismatch = (t: TFunction) => ({
  message: t('auth.password.mismatch'),
  path: ['confirm_password'],
});

/** A new password from a reset link: typed twice. */
export function createResetPasswordFormSchema(t: TFunction) {
  return z.object(newPasswordFields(t)).refine(confirms, mismatch(t));
}

export type ResetPasswordFormValues = z.infer<ReturnType<typeof createResetPasswordFormSchema>>;

/** A change by the signed-in user: the current password, then the new one twice. */
export function createChangePasswordFormSchema(t: TFunction) {
  return z
    .object({
      current_password: z.string().min(1, t('auth.password.currentRequired')),
      ...newPasswordFields(t),
    })
    .refine(confirms, mismatch(t));
}

export type ChangePasswordFormValues = z.infer<ReturnType<typeof createChangePasswordFormSchema>>;
