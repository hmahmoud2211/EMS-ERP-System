import * as SecureStore from 'expo-secure-store';

const UNLOCK_KEY = 'ems.unlock';
const UNLOCK_VALUE = 'biometric';

/**
 * - `unlocked`: the biometrics matched.
 * - `invalidated`: the item is gone or unreadable, as when the device's enrolled biometrics
 *   changed; only a password sign-in can follow.
 * - `failed`: the prompt was cancelled or didn't match; the user may try again.
 */
export type UnlockResult = 'unlocked' | 'invalidated' | 'failed';

// Readable only after the device's biometrics match, and only those enrolled when it was made:
// a change in enrollment makes it unreadable (SECURITY §3.8). Never in a backup or on another device.
function options(prompt: string): SecureStore.SecureStoreOptions {
  return {
    requireAuthentication: true,
    authenticationPrompt: prompt,
    keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
  };
}

/**
 * Makes the item that biometric unlock reads at start (D-085). Android asks for the biometrics
 * to write it; iOS asks only to read it. Written once, so the session's tokens can rotate freely.
 */
export async function createUnlockItem(prompt: string): Promise<void> {
  await deleteUnlockItem();
  await SecureStore.setItemAsync(UNLOCK_KEY, UNLOCK_VALUE, options(prompt));
}

/** Reads the item, which shows the system's biometric prompt. */
export async function readUnlockItem(prompt: string): Promise<UnlockResult> {
  try {
    const value = await SecureStore.getItemAsync(UNLOCK_KEY, options(prompt));
    return value === UNLOCK_VALUE ? 'unlocked' : 'invalidated';
  } catch {
    return 'failed';
  }
}

/** Deleting asks for nothing on either platform. */
export async function deleteUnlockItem(): Promise<void> {
  await SecureStore.deleteItemAsync(UNLOCK_KEY, {
    keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
  });
}
