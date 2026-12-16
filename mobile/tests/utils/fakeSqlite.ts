/**
 * The device's encrypted database for tests. `expo-sqlite` is native code, so `jest.setup.ts` puts
 * Node's own SQLite in its place: the SQL really runs. Like SQLCipher, a file opens only with the
 * key it was made with.
 */
import { DatabaseSync } from 'node:sqlite';

interface StoredFile {
  db: DatabaseSync;
  key: string | null;
}

const files = new Map<string, StoredFile>();

/** What this build and this device do; `resetOfflineFiles` puts it back. */
export const sqlite = { cipher: true, openFails: false };

export function resetOfflineFiles(): void {
  for (const file of files.values()) file.db.close();
  files.clear();
  Object.assign(sqlite, { cipher: true, openFails: false });
}

export function offlineFileExists(): boolean {
  return files.size > 0;
}

/** What the files hold, read past the key, to see that nothing else was stored or is left. */
export function storedRows(table: string): Record<string, unknown>[] {
  const [file] = files.values();
  return file ? file.db.prepare(`SELECT * FROM ${table}`).all() : [];
}

const KEY = /^PRAGMA key = "x'([0-9a-f]{64})'"$/;

class FakeDatabase {
  private closed = false;
  private unlocked = false;

  constructor(private readonly file: StoredFile) {}

  private use(): DatabaseSync {
    if (this.closed) throw new Error('Access to closed resource');
    if (!this.unlocked) throw new Error('Error code 26: file is not a database');
    return this.file.db;
  }

  async execAsync(source: string): Promise<void> {
    const key = KEY.exec(source)?.[1];
    if (key === undefined) {
      this.use().exec(source);
      return;
    }
    this.file.key ??= key;
    this.unlocked = this.file.key === key;
  }

  async getFirstAsync(source: string, ...values: string[]): Promise<unknown> {
    if (source === 'PRAGMA cipher_version') {
      return sqlite.cipher ? { cipher_version: '4.10.0 community' } : null;
    }
    return (
      this.use()
        .prepare(source)
        .get(...values) ?? null
    );
  }

  async getAllAsync(source: string, ...values: string[]): Promise<unknown[]> {
    return this.use()
      .prepare(source)
      .all(...values);
  }

  async runAsync(source: string, ...values: string[]): Promise<unknown> {
    return this.use()
      .prepare(source)
      .run(...values);
  }

  async closeAsync(): Promise<void> {
    this.closed = true;
  }
}

export async function openDatabaseAsync(name: string): Promise<FakeDatabase> {
  if (sqlite.openFails) throw new Error('Error code 14: unable to open database file');
  const file = files.get(name) ?? { db: new DatabaseSync(':memory:'), key: null };
  files.set(name, file);
  return new FakeDatabase(file);
}

export async function deleteDatabaseAsync(name: string): Promise<void> {
  const file = files.get(name);
  if (!file) throw new Error('Database not found');
  file.db.close();
  files.delete(name);
}
