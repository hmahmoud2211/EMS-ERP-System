import { zodResolver } from '@hookform/resolvers/zod';
import { router } from 'expo-router';
import { useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { ROUTES } from '@/config/routes';
import { startSession } from '@/providers/session';
import { beginMfaChallenge, type SessionEnd, useAuthStore } from '@/stores/authStore';
import { applyApiFieldErrors } from '@/validation/applyApiFieldErrors';

import { isMfaChallenge } from '../api/authApi';
import { createLoginFormSchema, type LoginFormValues } from '../schemas/loginFormSchema';
import { useLoginMutation } from './useAuthMutations';

// Why the last session ended, when the user didn't sign out themselves.
const NOTICES = {
  expired: 'auth.ended.expired',
  revoked: 'auth.ended.revoked',
  suspended: 'auth.ended.suspended',
} as const satisfies Record<Exclude<SessionEnd, 'signed_out'>, string>;

/** Sign-in: the password, then either a session or the MFA step (SECURITY §3). */
export function useLoginScreen() {
  const { t } = useTranslation();
  const schema = useMemo(() => createLoginFormSchema(t), [t]);
  const form = useForm<LoginFormValues>({
    resolver: zodResolver(schema),
    defaultValues: { identifier: '', password: '' },
    mode: 'onBlur',
    reValidateMode: 'onChange',
  });
  const login = useLoginMutation();
  const lastEnd = useAuthStore((state) => state.lastEnd);
  const [formError, setFormError] = useState<string | null>(null);

  const submit = form.handleSubmit(async (values) => {
    setFormError(null);
    try {
      const result = await login.mutateAsync(values);
      if (isMfaChallenge(result)) {
        beginMfaChallenge(result.challenge_token, result.expires_in);
        router.push(ROUTES.mfa);
        return;
      }
      await startSession(result);
    } catch (error) {
      const onFields = applyApiFieldErrors(error, form.setError, ['identifier', 'password']);
      if (!onFields) setFormError(apiErrorMessage(error, t));
    }
  });

  return {
    control: form.control,
    submit: () => void submit(),
    submitting: login.isPending,
    formError,
    notice: lastEnd && lastEnd !== 'signed_out' ? t(NOTICES[lastEnd]) : null,
  };
}
