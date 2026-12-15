import type { Control, Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormTextField } from '@/components';

import { PASSWORD_MIN_LENGTH } from '../schemas/passwordFormSchemas';

interface NewPasswordValues {
  new_password: string;
  confirm_password: string;
}

interface NewPasswordFieldsProps<Values extends NewPasswordValues> {
  control: Control<Values>;
  onSubmit: () => void;
}

/** A new password, typed twice; the system may offer a strong one (`newPassword`). */
export function NewPasswordFields<Values extends NewPasswordValues>({
  control,
  onSubmit,
}: NewPasswordFieldsProps<Values>) {
  const { t } = useTranslation();
  return (
    <>
      <FormTextField
        control={control}
        name={'new_password' as Path<Values>}
        label={t('auth.password.new')}
        helper={t('auth.password.helper', { min: PASSWORD_MIN_LENGTH })}
        required
        secureTextEntry
        autoComplete="new-password"
        textContentType="newPassword"
        returnKeyType="next"
      />
      <FormTextField
        control={control}
        name={'confirm_password' as Path<Values>}
        label={t('auth.password.confirm')}
        required
        secureTextEntry
        autoComplete="new-password"
        textContentType="newPassword"
        returnKeyType="go"
        onSubmitEditing={onSubmit}
      />
    </>
  );
}
