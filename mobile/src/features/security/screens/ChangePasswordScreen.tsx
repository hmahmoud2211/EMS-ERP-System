import { useTranslation } from 'react-i18next';

import { AppText, ScreenContainer } from '@/components';
import { ChangePasswordForm } from '@/features/auth';

import { useChangePasswordScreen } from '../hooks/useChangePasswordScreen';

export function ChangePasswordScreen() {
  const { t } = useTranslation();
  const form = useChangePasswordScreen();
  return (
    <ScreenContainer scroll title={t('auth.changePassword.title')}>
      <AppText tone="secondary">{t('security.passwordIntro')}</AppText>
      <ChangePasswordForm {...form} />
    </ScreenContainer>
  );
}
