import type { TFunction } from 'i18next';
import { z } from 'zod';

/** An email or an employee code, as `LoginRequest` and `PasswordResetRequest` take it. */
export function identifierField(t: TFunction) {
  return z
    .string()
    .trim()
    .min(1, t('auth.login.identifierRequired'))
    .max(254, t('validation.tooLong', { max: 254 }));
}

/** Matches `LoginRequest` (contracts/openapi.json); messages arrive in the interface language. */
export function createLoginFormSchema(t: TFunction) {
  return z.object({
    identifier: identifierField(t),
    password: z.string().min(1, t('auth.login.passwordRequired')),
  });
}

export type LoginFormValues = z.infer<ReturnType<typeof createLoginFormSchema>>;

/** A TOTP code from the app or a recovery code (`MfaVerifyRequest`). */
export function createMfaFormSchema(t: TFunction) {
  return z.object({
    code: z.string().trim().min(6, t('auth.mfa.codeInvalid')).max(32, t('auth.mfa.codeInvalid')),
  });
}

export type MfaFormValues = z.infer<ReturnType<typeof createMfaFormSchema>>;

/** `PasswordResetRequest`. */
export function createForgotPasswordFormSchema(t: TFunction) {
  return z.object({ identifier: identifierField(t) });
}

export type ForgotPasswordFormValues = z.infer<ReturnType<typeof createForgotPasswordFormSchema>>;
