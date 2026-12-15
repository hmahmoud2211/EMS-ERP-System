import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { useConfirmSignOut } from '@/hooks/useConfirmSignOut';

import { useChangePasswordForm } from './useChangePasswordForm';

/**
 * The change an administrator asked for (`must_change_password`). The protected layout keeps the
 * user here until the bootstrap stops asking, then opens Home.
 */
export function useChangePasswordRequiredScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const form = useChangePasswordForm(() => toast(t('auth.changePassword.done')));
  const confirmSignOut = useConfirmSignOut();
  return { form, confirmSignOut };
}
