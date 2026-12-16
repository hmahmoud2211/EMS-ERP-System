import type { SQLiteDatabase } from 'expo-sqlite';

/**
 * The offline store's tables, one step for each change. A step that was released is never edited:
 * a device goes on from the step it is at, with the changes still waiting to be sent.
 */
const STEPS: readonly string[] = [
  `CREATE TABLE cached_queries (
     organization_id TEXT NOT NULL,
     query_hash TEXT NOT NULL,
     query_key TEXT NOT NULL,
     data TEXT NOT NULL,
     app_version TEXT NOT NULL,
     saved_at INTEGER NOT NULL,
     PRIMARY KEY (organization_id, query_hash)
   ) WITHOUT ROWID;
   CREATE TABLE sync_entries (
     position INTEGER PRIMARY KEY AUTOINCREMENT,
     id TEXT NOT NULL UNIQUE,
     entry TEXT NOT NULL
   );`,
];

/** Brings the tables to the app's own step, each step whole or not at all. */
export async function migrate(db: SQLiteDatabase): Promise<void> {
  const row = await db.getFirstAsync<{ user_version: number }>('PRAGMA user_version');
  const done = row?.user_version ?? 0;
  for (let step = done; step < STEPS.length; step += 1) {
    await db.execAsync(`BEGIN; ${STEPS[step]} PRAGMA user_version = ${step + 1}; COMMIT;`);
  }
}
