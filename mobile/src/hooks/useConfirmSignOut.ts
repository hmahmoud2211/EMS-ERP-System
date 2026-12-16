import { useTranslation } from 'react-i18next';

import { syncNow, unsentCount } from '@/offline';
import { signOut } from '@/providers/session';
import { waitAtMost } from '@/utils/waitAtMost';

import { useConfirm } from './useConfirm';

// Long enough to send a few changes; after that, the user hears how many are left.
const LAST_SYNC_MS = 5_000;

/**
 * Asks, then signs out (D-080): on More, and on screens that hold the user until they act. What
 * wasn't sent yet is tried once more, and the question says what would be lost (SECURITY §15).
 */
export function useConfirmSignOut(): () => void {
  const { t } = useTranslation();
  const confirm = useConfirm();
  const confirmSignOut = async () => {
    if (unsentCount() > 0) await waitAtMost(syncNow(), LAST_SYNC_MS);
    const unsent = unsentCount();
    const confirmed = await confirm({
      title: t('signOut.title'),
      message: unsent > 0 ? t('signOut.unsentMessage', { count: unsent }) : t('signOut.message'),
      confirmLabel: t('actions.signOut'),
      destructive: true,
    });
    if (confirmed) await signOut();
  };
  return () => void confirmSignOut();
}
