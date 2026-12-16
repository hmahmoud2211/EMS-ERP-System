import type { QueryKey } from '@tanstack/react-query';
import { hashKey } from '@tanstack/react-query';
import Constants from 'expo-constants';

import { offlineStore } from './database';

const DAY_MS = 24 * 60 * 60_000;
/** Older answers are forgotten: who may see what could have changed since (Rule §21). */
export const CACHED_DAYS = 7;

export interface CachedQuery {
  key: QueryKey;
  data: unknown;
  savedAt: number;
}

interface Row {
  query_key: string;
  data: string;
  saved_at: number;
}

// Another version of the app may read an answer differently, so it starts without the old ones.
const appVersion = () => Constants.expoConfig?.version ?? '';

/** Keeps an answer of the API for when there is no network. */
export async function saveCachedQuery(organizationId: string, query: CachedQuery): Promise<void> {
  const db = await offlineStore();
  await db?.runAsync(
    `INSERT OR REPLACE INTO cached_queries
       (organization_id, query_hash, query_key, data, app_version, saved_at)
     VALUES (?, ?, ?, ?, ?, ?)`,
    organizationId,
    hashKey(query.key),
    JSON.stringify(query.key),
    JSON.stringify(query.data),
    appVersion(),
    query.savedAt,
  );
}

/** Forgets an answer the user may no longer read. */
export async function dropCachedQuery(organizationId: string, key: QueryKey): Promise<void> {
  const db = await offlineStore();
  await db?.runAsync(
    'DELETE FROM cached_queries WHERE organization_id = ? AND query_hash = ?',
    organizationId,
    hashKey(key),
  );
}

/** What is kept of an organization, after forgetting what is too old or another version's. */
export async function loadCachedQueries(
  organizationId: string,
  now: number,
): Promise<CachedQuery[]> {
  const db = await offlineStore();
  if (!db) return [];
  await db.runAsync(
    'DELETE FROM cached_queries WHERE saved_at < ? OR saved_at > ? OR app_version <> ?',
    now - CACHED_DAYS * DAY_MS,
    // A clock set back since would keep them for longer.
    now + DAY_MS,
    appVersion(),
  );
  const rows = await db.getAllAsync<Row>(
    'SELECT query_key, data, saved_at FROM cached_queries WHERE organization_id = ?',
    organizationId,
  );
  return rows.map((row) => ({
    key: JSON.parse(row.query_key) as QueryKey,
    data: JSON.parse(row.data) as unknown,
    savedAt: row.saved_at,
  }));
}
