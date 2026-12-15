import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useLanguage, useLanguageSwitch } from '@/localization';
import { startSession } from '@/providers/session';
import { beginMfaChallenge, type SessionEnd, useAuthStore } from '@/stores/authStore';
import { useApiForm } from '@/validation/useApiForm';

import { isMfaChallenge } from '../api/authApi';
import { createLoginFormSchema } from '../schemas/loginFormSchema';
import { useLoginMutation } from './useAuthMutations';

// Why the last session ended, when the user didn't sign out themselves.
const NOTICES = {
  expired: 'auth.ended.expired',
  revoked: 'auth.ended.revoked',
  suspended: 'auth.ended.suspended',
  biometrics_changed: 'auth.ended.biometricsChanged',
} as const satisfies Record<Exclude<SessionEnd, 'signed_out'>, string>;

/** Sign-in: the password, then either a session or the MFA step (SECURITY §3). */
export function useLoginScreen() {
  const { t } = useTranslation();
  const { form, formError, submitWith } = useApiForm({
    schema: createLoginFormSchema,
    defaultValues: { identifier: '', password: '' },
    apiFields: ['identifier', 'password'],
  });
  const login = useLoginMutation();
  const lastEnd = useAuthStore((state) => state.lastEnd);
  const otherLanguage = useLanguage() === 'ar' ? 'en' : 'ar';
  const switchLanguage = useLanguageSwitch();

  const submit = submitWith(async (values) => {
    const result = await login.mutateAsync(values);
    if (isMfaChallenge(result)) {
      beginMfaChallenge(result.challenge_token, result.expires_in);
      router.push(ROUTES.mfa);
      return;
    }
    await startSession(result);
  });

  return {
    control: form.control,
    submit: () => void submit(),
    submitting: login.isPending,
    formError,
    notice: lastEnd && lastEnd !== 'signed_out' ? t(NOTICES[lastEnd]) : null,
    forgotPassword: () => router.push(ROUTES.forgotPassword),
    /** The other language's own name, such as "العربية" while in English. */
    otherLanguageName: t(`language.names.${otherLanguage}`),
    switchLanguage: () => void switchLanguage(otherLanguage),
  };
}
