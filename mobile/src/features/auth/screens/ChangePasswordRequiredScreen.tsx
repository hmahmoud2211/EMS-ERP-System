import { useTranslation } from 'react-i18next';

import { AppButton } from '@/components';

import { AuthFrame } from '../components/AuthFrame';
import { ChangePasswordForm } from '../components/ChangePasswordForm';
import { useChangePasswordRequiredScreen } from '../hooks/useChangePasswordRequiredScreen';

export function ChangePasswordRequiredScreen() {
  const { t } = useTranslation();
  const { form, confirmSignOut } = useChangePasswordRequiredScreen();
  return (
    <AuthFrame
      icon="key-outline"
      title={t('auth.changePassword.title')}
      message={t('auth.changePassword.required')}
      footer={
        <AppButton label={t('actions.signOut')} onPress={confirmSignOut} variant="tertiary" />
      }
    >
      <ChangePasswordForm {...form} />
    </AuthFrame>
  );
}
