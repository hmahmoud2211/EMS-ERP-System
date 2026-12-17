import { useTranslation } from 'react-i18next';

import { useIsOnline } from '@/api/onlineStatus';
import type { AppIconName } from '@/components';
import { useSyncStatus } from '@/offline';

export interface ConnectionNotice {
  text: string;
  icon: AppIconName;
  /** There are changes to look at. */
  opens: boolean;
}

/** What the connection holds back (Rule §21): the device is offline, or changes made on it
 * haven't arrived. Null when all is well. */
export function useConnectionNotice(): ConnectionNotice | null {
  const { t } = useTranslation();
  const online = useIsOnline();
  const sync = useSyncStatus();
  if (sync.attention > 0) {
    const text = t('sync.banner.attention', { count: sync.attention });
    return { text, icon: 'sync-alert', opens: true };
  }
  if (sync.waiting > 0) {
    const count = sync.waiting;
    return online
      ? { text: t('sync.banner.waiting', { count }), icon: 'sync', opens: true }
      : { text: t('sync.banner.offline', { count }), icon: 'cloud-off-outline', opens: true };
  }
  if (online) return null;
  return { text: t('states.offlineBanner'), icon: 'cloud-off-outline', opens: false };
}
