import { useApiForm } from '@/validation/useApiForm';

import { createChangePasswordFormSchema } from '../schemas/passwordFormSchemas';
import { useChangePasswordMutation } from './useAuthMutations';

/**
 * The signed-in user's password change, for `ChangePasswordForm`. The API keeps this session and
 * ends the account's others; `onChanged` runs once the bootstrap has the change.
 */
export function useChangePasswordForm(onChanged: () => void) {
  const { form, formError, submitWith } = useApiForm({
    schema: createChangePasswordFormSchema,
    defaultValues: { current_password: '', new_password: '', confirm_password: '' },
    apiFields: ['current_password', 'new_password'],
  });
  const change = useChangePasswordMutation();
  const submit = submitWith(async ({ current_password, new_password }) => {
    await change.mutateAsync({ current_password, new_password });
    form.reset();
    onChanged();
  });
  return {
    control: form.control,
    submit: () => void submit(),
    submitting: change.isPending,
    formError,
  };
}
