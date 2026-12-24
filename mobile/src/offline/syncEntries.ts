import type { QueryKey } from '@tanstack/react-query';

import type { TranslationKey } from '@/localization';

import { offlineStore } from './database';

/**
 * - `waiting`: it is sent as soon as the API can be reached.
 * - `conflict`: somebody changed the record since; the user decides what counts.
 * - `refused`: the API didn't accept it; the user sends it again or removes it.
 */
export type SyncState = 'waiting' | 'conflict' | 'refused';

export interface SyncProblem {
  code: string;
  /** The API's own words, in the language of the request. */
  message: string | null;
}

/** An accepted change of one item of a cached list, by the item's `id`. */
export interface SyncMerge {
  queryKey: QueryKey;
  id: string;
  values: Record<string, unknown>;
}

/** A change made on this device, as it is sent (Rule §21). */
export interface SyncChange {
  /** What it is, such as `attendance.sync.checkIn`: shown while it waits. */
  title: TranslationKey;
  /** Changes of one kind of record go one after the other, in the order they were made. */
  lane: string;
  /** A `PUT` is the whole record, so a later one takes the place of one that still waits. */
  method: 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  path: string;
  /** For a `PUT` that isn't the whole record: which part of it this is, such as one line of a
   * count. Only the same part takes its place. */
  part?: string;
  /** Exactly what is sent, with the `version` it was based on if the record has one. */
  body: Record<string, unknown>;
  /** The queries to ask again once it arrived. */
  refreshes: QueryKey[];
  /** What it changes in lists that are too long to ask for again after each of many changes: they
   * show it at once, and are asked for again the next time they are opened. */
  merges?: SyncMerge[];
  /** The queries that the API's answer is the new data of: the record as it is now. */
  answers?: QueryKey[];
  /** The calendar date it is about, such as the first day of a week, to tell it from others. */
  about?: string;
  /** The record or the part it is of, by the name the user knows it by, such as a product. */
  named?: string;
  /** What the record will be, for its screen to show until the change arrives. */
  shown?: unknown;
}

export interface SyncEntry extends SyncChange {
  id: string;
  /** Its `Idempotency-Key`: however often it is sent, it counts once. */
  key: string;
  organizationId: string;
  madeAt: number;
  attempts: number;
  nextAttemptAt: number;
  state: SyncState;
  problem: SyncProblem | null;
}

const read = (row: { entry: string }) => JSON.parse(row.entry) as SyncEntry;

/** Stores a change before it is sent; false if this device can't keep it. */
export async function addEntry(entry: SyncEntry): Promise<boolean> {
  const db = await offlineStore();
  if (!db) return false;
  const text = JSON.stringify(entry);
  await db.runAsync('INSERT INTO sync_entries (id, entry) VALUES (?, ?)', entry.id, text);
  return true;
}

export async function saveEntry(entry: SyncEntry): Promise<void> {
  const db = await offlineStore();
  const text = JSON.stringify(entry);
  await db?.runAsync('UPDATE sync_entries SET entry = ? WHERE id = ?', text, entry.id);
}

export async function removeEntry(id: string): Promise<void> {
  const db = await offlineStore();
  await db?.runAsync('DELETE FROM sync_entries WHERE id = ?', id);
}

/** Every change that hasn't arrived yet, oldest first. */
export async function listEntries(): Promise<SyncEntry[]> {
  const db = await offlineStore();
  const rows = await db?.getAllAsync<{ entry: string }>(
    'SELECT entry FROM sync_entries ORDER BY position',
  );
  return (rows ?? []).map(read);
}
