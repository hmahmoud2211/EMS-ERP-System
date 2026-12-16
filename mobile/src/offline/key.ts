import { getRandomBytesAsync } from 'expo-crypto';
import * as SecureStore from 'expo-secure-store';

const KEY_ITEM = 'ems.offline-key';
const KEY_BYTES = 32;
// Readable only while the device is unlocked, and never copied to a backup or another device.
const OPTIONS: SecureStore.SecureStoreOptions = {
  keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
};
const IS_KEY = /^[0-9a-f]{64}$/;

function hex(bytes: Uint8Array): string {
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('');
}

/** The key of the offline store: 256 random bits, made once for each session on this device. */
export async function offlineKey(): Promise<string> {
  const saved = await SecureStore.getItemAsync(KEY_ITEM, OPTIONS);
  if (saved !== null && IS_KEY.test(saved)) return saved;
  const key = hex(await getRandomBytesAsync(KEY_BYTES));
  await SecureStore.setItemAsync(KEY_ITEM, key, OPTIONS);
  return key;
}

/** Without its key, what was stored can't be read by anybody, whatever is left of the file. */
export async function forgetOfflineKey(): Promise<void> {
  await SecureStore.deleteItemAsync(KEY_ITEM, OPTIONS);
}
