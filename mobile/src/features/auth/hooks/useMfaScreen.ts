import { router } from 'expo-router';
import { useState } from 'react';

import { isApiError } from '@/api';
import { ROUTES } from '@/config/routes';
import { startSession } from '@/providers/session';
import { useAuthStore } from '@/stores/authStore';
import { useApiForm } from '@/validation/useApiForm';

import { createMfaFormSchema } from '../schemas/loginFormSchema';
import { useVerifyMfaMutation } from './useAuthMutations';

/** The second step of sign-in: a code from the authenticator app, or a recovery code. */
export function useMfaScreen() {
  const challenge = useAuthStore((state) => state.mfaChallenge);
  const { form, formError, submitWith } = useApiForm({
    schema: createMfaFormSchema,
    defaultValues: { code: '' },
    apiFields: ['code'],
  });
  const verify = useVerifyMfaMutation();
  // The challenge is unknown, expired, used, or out of attempts: only a new sign-in helps.
  const [expired, setExpired] = useState(false);

  const submit = submitWith(
    async ({ code }) => {
      if (!challenge) return;
      await startSession(await verify.mutateAsync({ challenge_token: challenge.token, code }));
    },
    (error) => {
      // The API's message still shows, under the field that can no longer be used.
      if (isApiError(error) && error.code === 'auth.mfa_challenge_invalid') setExpired(true);
      return false;
    },
  );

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
