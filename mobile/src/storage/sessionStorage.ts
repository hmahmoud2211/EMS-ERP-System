import * as SecureStore from 'expo-secure-store';
import { z } from 'zod';

const SESSION_KEY = 'ems.session';
// Readable only while the device is unlocked, and never copied to a backup or another device.
const OPTIONS: SecureStore.SecureStoreOptions = {
  keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
};

const storedSessionSchema = z.object({
  refreshToken: z.string().min(1),
  sessionId: z.string().min(1),
  organizationId: z.string().min(1).nullable(),
  // Biometric unlock is on: the token is used only after the unlock item is read (D-085).
  biometricLock: z.boolean().optional(),
});

/** What survives a restart: the refresh token, never the access token (D-005). */
export type StoredSession = z.infer<typeof storedSessionSchema>;

/** The saved session, or null. A value that can't be read is wiped rather than trusted. */
export async function loadSession(): Promise<StoredSession | null> {
  const raw = await SecureStore.getItemAsync(SESSION_KEY, OPTIONS);
  if (raw === null) return null;
  try {
    const parsed = storedSessionSchema.safeParse(JSON.parse(raw));
    if (parsed.success) return parsed.data;
  } catch {
    // Not JSON: fall through and wipe it.
  }
  await clearSession();
  return null;
}

/** Saves only the schema's fields: anything else on the object stays off the device. */
export async function saveSession(session: StoredSession): Promise<void> {
  const value = JSON.stringify(storedSessionSchema.parse(session));
  await SecureStore.setItemAsync(SESSION_KEY, value, OPTIONS);
}

export async function clearSession(): Promise<void> {
  await SecureStore.deleteItemAsync(SESSION_KEY, OPTIONS);
}
