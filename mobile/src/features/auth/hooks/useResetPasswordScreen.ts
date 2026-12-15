import { router } from 'expo-router';
import { useState } from 'react';

import { isApiError } from '@/api';
import { ROUTES } from '@/config/routes';
import { endSession } from '@/providers/session';
import { useApiForm } from '@/validation/useApiForm';

import { createResetPasswordFormSchema } from '../schemas/passwordFormSchemas';
import { useConfirmPasswordResetMutation } from './useAuthMutations';
import { useLinkToken } from './useLinkToken';

/** A new password from the reset email's link (SECURITY §3.6). */
export function useResetPasswordScreen() {
  const token = useLinkToken();
  const { form, formError, submitWith } = useApiForm({
    schema: createResetPasswordFormSchema,
    defaultValues: { new_password: '', confirm_password: '' },
    apiFields: ['new_password'],
  });
  const reset = useConfirmPasswordResetMutation();
  // Unknown, expired, or used: the API gives one answer for all, and a new link is the way on.
  const [linkFailed, setLinkFailed] = useState(false);

  const submit = submitWith(
    async ({ new_password }) => {
      if (!token) return;
      await reset.mutateAsync({ token, new_password });
      // The API ended every session of the account; this device forgets its own too.
      await endSession('signed_out');
    },
    (error) => {
      const invalid = isApiError(error) && error.code === 'auth.reset_token_invalid';
      if (invalid) setLinkFailed(true);
      return invalid;
    },
  );

  return {
    invalid: token === null || linkFailed,
    done: reset.isSuccess,
    control: form.control,
    submit: () => void submit(),
    submitting: reset.isPending,
    formError,
    signIn: () => router.replace(ROUTES.login),
    requestNewLink: () => router.replace(ROUTES.forgotPassword),
  };
}
