import { deleteDatabaseAsync, openDatabaseAsync, type SQLiteDatabase } from 'expo-sqlite';

import { logger } from '@/utils/logger';

import { forgetOfflineKey, offlineKey } from './key';
import { migrate } from './schema';

const FILE = 'ems-offline.db';
// SQLite's answer to a wrong key, and to a damaged file: what is in it can't be read any more.
const UNREADABLE = /file is not a database|malformed/i;

/** This build has SQLite without SQLCipher: nothing may be stored, as it would be readable. */
class NotEncryptedError extends Error {
  constructor() {
    super('offline.not_encrypted');
  }
}

let allowed = false;
let opening: Promise<SQLiteDatabase> | null = null;
let wiping: Promise<void> = Promise.resolve();

async function open(): Promise<SQLiteDatabase> {
  const key = await offlineKey();
  const db = await openDatabaseAsync(FILE);
  try {
    // The key comes first: SQLCipher reads and writes nothing before it.
    await db.execAsync(`PRAGMA key = "x'${key}'"`);
    const cipher = await db.getFirstAsync<{ cipher_version?: string }>('PRAGMA cipher_version');
    if (!cipher?.cipher_version) throw new NotEncryptedError();
    await migrate(db);
    return db;
  } catch (error) {
    await db.closeAsync().catch(() => undefined);
    throw error;
  }
}

async function openOrReplace(): Promise<SQLiteDatabase> {
  await wiping;
  try {
    return await open();
  } catch (error) {
    if (!(error instanceof Error && UNREADABLE.test(error.message))) throw error;
    logger.warn('offline.store_replaced');
    await deleteDatabaseAsync(FILE);
    return open();
  }
}

/** A session began, or was restored: from now on the store may be opened (SECURITY §15). */
export function allowOfflineStore(): void {
  allowed = true;
}

/**
 * The encrypted store of this device (Rule §21), opened on first use; null without a session, and
 * when it can't be opened. The app then works online only, and never stores anything in the clear.
 */
export async function offlineStore(): Promise<SQLiteDatabase | null> {
  if (!allowed) return null;
  opening ??= openOrReplace();
  const current = opening;
  try {
    const db = await current;
    return allowed && opening === current ? db : null;
  } catch (error) {
    if (opening === current) opening = null;
    const reason = error instanceof NotEncryptedError ? 'not_encrypted' : 'unavailable';
    logger.warn('offline.store_unavailable', { reason });
    return null;
  }
}

async function wipe(current: Promise<SQLiteDatabase> | null): Promise<void> {
  try {
    // The key goes first: if the app is stopped here, what is left of the file is unreadable.
    await forgetOfflineKey();
  } finally {
    const db = await current?.catch(() => null);
    await db?.closeAsync().catch(() => undefined);
    // There is no file if nothing was ever stored.
    await deleteDatabaseAsync(FILE).catch(() => undefined);
  }
}

/** Deletes everything kept on this device, and the key it could be read with (SECURITY §15). */
export function wipeOfflineStore(): Promise<void> {
  allowed = false;
  const current = opening;
  opening = null;
  const done = wiping.then(() => wipe(current));
  wiping = done.catch(() => undefined);
  return done;
}
