/**
 * Working without a network, for approved workflows only (Rule §21): an encrypted store on the
 * device, the answers kept in it, and the queue of changes to send.
 */
export { endOffline, resumeOffline, startOffline } from './lifecycle';
export { isKept, KEPT_OFFLINE } from './queryKeeper';
export { sendOrKeep, type SendResult } from './sendOrKeep';
export { discardEntry, sendAgain, sendMineAnyway } from './syncDecisions';
export type { SyncChange, SyncEntry, SyncProblem, SyncState } from './syncEntries';
export { syncNow } from './syncRunner';
export { unsentCount } from './syncStore';
export { useOfflineSync } from './useOfflineSync';
export {
  type KeptChange,
  type SyncStatus,
  useKeptChange,
  useKeptParts,
  useSyncStatus,
  useWaitingChanges,
} from './useSyncStatus';
