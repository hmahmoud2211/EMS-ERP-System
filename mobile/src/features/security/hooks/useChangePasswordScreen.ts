import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useChangePasswordForm } from '@/features/auth';

/** Changes the password from Security; the API signs the account's other devices out. */
export function useChangePasswordScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  return useChangePasswordForm(() => {
    toast(t('auth.changePassword.done'));
    if (router.canGoBack()) router.back();
    else router.replace(ROUTES.security);
  });
}
