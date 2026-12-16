import { logger } from '@/utils/logger';

import { allowOfflineStore, wipeOfflineStore } from './database';
import { restoreQueries } from './queryKeeper';
import { stopTimer } from './syncRunner';
import { publishEntries, useSyncStore } from './syncStore';

/** A new session starts with nothing of an earlier one (SECURITY §15). */
export async function startOffline(): Promise<void> {
  try {
    await wipeOfflineStore();
    allowOfflineStore();
  } catch {
    // Without the keychain nothing can be kept safely: this session works online only.
    logger.warn('offline.unavailable');
  }
}

/** Brings back what the saved session kept on this device. */
export async function resumeOffline(organizationId: string | null): Promise<void> {
  allowOfflineStore();
  if (organizationId) await restoreQueries(organizationId);
  await publishEntries();
}

/** Forgets everything kept on this device, unsent changes included. */
export async function endOffline(): Promise<void> {
  stopTimer();
  useSyncStore.setState({ entries: [] });
  await wipeOfflineStore();
}
