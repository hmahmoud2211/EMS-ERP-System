import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { AppButton, FormErrorMessage, FormTextField } from '@/components';

import type { ChangePasswordFormValues } from '../schemas/passwordFormSchemas';
import { NewPasswordFields } from './NewPasswordFields';

export interface ChangePasswordFormProps {
  control: Control<ChangePasswordFormValues>;
  submit: () => void;
  submitting: boolean;
  formError: string | null;
}

/** The current password and a new one; from `useChangePasswordForm`. */
export function ChangePasswordForm({
  control,
  submit,
  submitting,
  formError,
}: ChangePasswordFormProps) {
  const { t } = useTranslation();
  return (
    <>
      <FormTextField
        control={control}
        name="current_password"
        label={t('auth.password.current')}
        required
        secureTextEntry
        autoComplete="current-password"
        textContentType="password"
        returnKeyType="next"
      />
      <NewPasswordFields control={control} onSubmit={submit} />
      {formError && <FormErrorMessage message={formError} />}
      <AppButton label={t('auth.changePassword.submit')} onPress={submit} loading={submitting} />
    </>
  );
}
