import type { TFunction } from 'i18next';
import { z } from 'zod';

/** `TotpEnrollmentRequest`: setting up MFA asks for the password first. */
export function createMfaPasswordFormSchema(t: TFunction) {
  return z.object({
    current_password: z
      .string()
      .min(1, t('auth.password.currentRequired'))
      .max(128, t('validation.tooLong', { max: 128 })),
  });
}

export type MfaPasswordFormValues = z.infer<ReturnType<typeof createMfaPasswordFormSchema>>;

/** `TotpConfirmRequest`: the six digits the authenticator app shows. */
export function createTotpCodeFormSchema(t: TFunction) {
  return z.object({
    code: z
      .string()
      .trim()
      .regex(/^\d{6}$/, t('security.mfa.codeInvalid')),
  });
}

export type TotpCodeFormValues = z.infer<ReturnType<typeof createTotpCodeFormSchema>>;
