import { useTranslation } from 'react-i18next';

import { signOut } from '@/providers/session';

import { useConfirm } from './useConfirm';

/** Asks, then signs out (D-080): on More, and on screens that hold the user until they act. */
export function useConfirmSignOut(): () => void {
  const { t } = useTranslation();
  const confirm = useConfirm();
  const confirmSignOut = async () => {
    const confirmed = await confirm({
      title: t('signOut.title'),
      message: t('signOut.message'),
      confirmLabel: t('actions.signOut'),
      destructive: true,
    });
    if (confirmed) await signOut();
  };
  return () => void confirmSignOut();
}
