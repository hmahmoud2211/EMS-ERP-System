import * as SecureStore from 'expo-secure-store';

import { createUnlockItem } from '@/storage/unlockStorage';

import { SAVED_SESSION } from './appRouter';

/** How the device's biometric prompt answers the next reads (and Android's writes). */
export function setBiometrics(answer: 'match' | 'cancel' | 'changed'): void {
  (SecureStore as unknown as { __setBiometrics: (to: typeof answer) => void }).__setBiometrics(
    answer,
  );
}

/** A saved session behind biometric unlock, as turning it on leaves the device. */
export const LOCKED_SESSION = { ...SAVED_SESSION, biometricLock: true };

export async function saveUnlockItem(): Promise<void> {
  await createUnlockItem('test');
}

/** Whether the unlock item is still on the device, read without a prompt. */
export async function unlockItemSaved(): Promise<boolean> {
  return (await SecureStore.getItemAsync('ems.unlock')) !== null;
}
