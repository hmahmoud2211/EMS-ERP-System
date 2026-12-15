import { zodResolver } from '@hookform/resolvers/zod';
import { router } from 'expo-router';
import { useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage, isApiError } from '@/api';
import { ROUTES } from '@/config/routes';
import { startSession } from '@/providers/session';
import { useAuthStore } from '@/stores/authStore';
import { applyApiFieldErrors } from '@/validation/applyApiFieldErrors';

import { createMfaFormSchema, type MfaFormValues } from '../schemas/loginFormSchema';
import { useVerifyMfaMutation } from './useAuthMutations';

/** The second step of sign-in: a code from the authenticator app, or a recovery code. */
export function useMfaScreen() {
  const { t } = useTranslation();
  const challenge = useAuthStore((state) => state.mfaChallenge);
  const schema = useMemo(() => createMfaFormSchema(t), [t]);
  const form = useForm<MfaFormValues>({
    resolver: zodResolver(schema),
    defaultValues: { code: '' },
    mode: 'onBlur',
    reValidateMode: 'onChange',
  });
  const verify = useVerifyMfaMutation();
  const [formError, setFormError] = useState<string | null>(null);
  // The challenge is unknown, expired, used, or out of attempts: only a new sign-in helps.
  const [expired, setExpired] = useState(false);

  const submit = form.handleSubmit(async ({ code }) => {
    if (!challenge) return;
    setFormError(null);
    try {
      await startSession(await verify.mutateAsync({ challenge_token: challenge.token, code }));
    } catch (error) {
      if (isApiError(error) && error.code === 'auth.mfa_challenge_invalid') setExpired(true);
      if (!applyApiFieldErrors(error, form.setError, ['code'])) {
        setFormError(apiErrorMessage(error, t));
      }
    }
  });

  const backToSignIn = () => {
    useAuthStore.setState({ mfaChallenge: null });
    router.replace(ROUTES.login);
  };

  return {
    missing: challenge === null,
    control: form.control,
    submit: () => void submit(),
    submitting: verify.isPending,
    formError,
    expired,
    backToSignIn,
  };
}
