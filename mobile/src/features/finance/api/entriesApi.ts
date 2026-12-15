import { resourceApi, type Schema } from '@/api';

export type EntryListItem = Schema<'JournalEntryListItem'>;
export type EntryRead = Schema<'JournalEntryRead'>;
export type LineRead = Schema<'JournalLineRead'>;
export type LineWrite = Schema<'JournalLineWrite'>;
export type EntryStatus = Schema<'EntryStatus'>;

/** The ledger's entries (D-095), the latest first: drafts are changed and deleted, posted ones
 * only reversed. Used only through this feature's hooks (Rule §8). */
export const entriesApi = resourceApi<
  EntryListItem,
  EntryRead,
  Schema<'JournalEntryCreate'>,
  Schema<'JournalEntryUpdate'>
>('/journal-entries');
