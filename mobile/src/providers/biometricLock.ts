import {
  createUnlockItem,
  deleteUnlockItem,
  readUnlockItem,
  type UnlockResult,
} from '@/storage/unlockStorage';
import { useAuthStore } from '@/stores/authStore';

import { endSession, renewSession, updateStored } from './session';

/**
 * Unlocks the saved session (SECURITY §3.8): the system's biometric prompt, then the usual
 * renewal, so the API still checks the session. Biometrics that changed since unlock was turned
 * on end the session: only the password can start another.
 */
export async function unlockSession(prompt: string): Promise<UnlockResult> {
  if (useAuthStore.getState().status !== 'locked') return 'failed';
  const result = await readUnlockItem(prompt);
  if (result === 'invalidated') await endSession('biometrics_changed');
  if (result === 'unlocked') await renewSession();
  return result;
}

/**
 * Turns biometric unlock on for this device's session (D-085). The item comes first: if the app
 * stops in between, a stray item unlocks nothing, while a lock without its item would end the
 * session. Rejects when the biometrics don't match, as Android asks for them to write the item.
 */
export async function enableBiometricLock(prompt: string): Promise<void> {
  await createUnlockItem(prompt);
  const saved = await updateStored((stored) => ({ ...stored, biometricLock: true }));
  if (saved) useAuthStore.setState({ biometricLock: true });
  else await deleteUnlockItem();
}

/** Turns it off: the session first, then the item, for the same reason. */
export async function disableBiometricLock(): Promise<void> {
  await updateStored(({ biometricLock: _, ...stored }) => stored);
  useAuthStore.setState({ biometricLock: false });
  await deleteUnlockItem();
}
