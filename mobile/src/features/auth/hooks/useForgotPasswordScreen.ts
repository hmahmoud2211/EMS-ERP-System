import { router } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useApiForm } from '@/validation/useApiForm';

import { createForgotPasswordFormSchema } from '../schemas/loginFormSchema';
import { useRequestPasswordResetMutation } from './useAuthMutations';

/**
 * Asks for a reset link. The answer is the same whether or not an account matches, so the
 * screen never says which (SECURITY §3).
 */
export function useForgotPasswordScreen() {
  const { form, formError, submitWith } = useApiForm({
    schema: createForgotPasswordFormSchema,
    defaultValues: { identifier: '' },
    apiFields: ['identifier'],
  });
  const request = useRequestPasswordResetMutation();
  const submit = submitWith(async (values) => {
    await request.mutateAsync(values);
  });
  return {
    control: form.control,
    submit: () => void submit(),
    submitting: request.isPending,
    sent: request.isSuccess,
    formError,
    backToSignIn: () => (router.canGoBack() ? router.back() : router.replace(ROUTES.login)),
  };
}
