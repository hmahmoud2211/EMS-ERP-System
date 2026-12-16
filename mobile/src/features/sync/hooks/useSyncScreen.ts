import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage, useIsOnline } from '@/api';
import { useToast } from '@/components';
import { useConfirm } from '@/hooks/useConfirm';
import {
  discardEntry,
  sendAgain,
  sendMineAnyway,
  type SyncEntry,
  syncNow,
  unsentCount,
  useSyncStatus,
} from '@/offline';

/** The changes of this device that haven't arrived, and what the user decides about them. */
export function useSyncScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const confirm = useConfirm();
  const online = useIsOnline();
  const { entries } = useSyncStatus();
  const [busy, setBusy] = useState(false);

  const run = async (work: () => Promise<void>) => {
    const before = unsentCount();
    setBusy(true);
    try {
      await work();
      toast(t(unsentCount() < before ? 'sync.sent' : 'sync.stillWaiting'));
    } catch (error) {
      toast(apiErrorMessage(error, t));
    } finally {
      setBusy(false);
    }
  };
  const remove = async (entry: SyncEntry) => {
    const confirmed = await confirm({
      title: t('sync.removeTitle'),
      message: t('sync.removeMessage'),
      confirmLabel: t('sync.remove'),
      destructive: true,
    });
    if (!confirmed) return;
    await discardEntry(entry);
    toast(t('sync.removed'));
  };
  const replace = async (entry: SyncEntry) => {
    const confirmed = await confirm({
      title: t('sync.sendMineTitle'),
      message: t('sync.sendMineMessage'),
      confirmLabel: t('sync.sendMine'),
      destructive: true,
    });
    if (confirmed) await run(() => sendMineAnyway(entry));
  };

  return {
    entries,
    busy,
    online,
    canSendNow: online && entries.some((entry) => entry.state === 'waiting'),
    sendNow: () => void run(syncNow),
    sendAgain: (entry: SyncEntry) => void run(() => sendAgain(entry)),
    sendMine: (entry: SyncEntry) => void replace(entry),
    remove: (entry: SyncEntry) => void remove(entry),
  };
}
