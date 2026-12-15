import { useTranslation } from 'react-i18next';

import { useConfirm } from '@/hooks/useConfirm';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { signOut } from '@/providers/session';

/** More before profile, preferences, and Administration (P1-23, P1-24): the account and sign-out. */
export function useMoreScreen() {
  const { t } = useTranslation();
  const summary = useSessionSummary();
  const confirm = useConfirm();
  const confirmSignOut = async () => {
    const confirmed = await confirm({
      title: t('more.signOut.title'),
      message: t('more.signOut.message'),
      confirmLabel: t('actions.signOut'),
      destructive: true,
    });
    if (confirmed) await signOut();
  };
  return { summary, confirmSignOut: () => void confirmSignOut() };
}
