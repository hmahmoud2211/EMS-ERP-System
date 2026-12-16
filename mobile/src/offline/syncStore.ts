import { create } from 'zustand';

import { listEntries, type SyncEntry } from './syncEntries';

/** The changes that haven't arrived yet, as the screens show them. The store on disk leads. */
export const useSyncStore = create<{ entries: readonly SyncEntry[] }>()(() => ({ entries: [] }));

/** How many changes of this device haven't arrived. */
export function unsentCount(): number {
  return useSyncStore.getState().entries.length;
}

/** Shows what is stored now, after a change of it. */
export async function publishEntries(): Promise<void> {
  useSyncStore.setState({ entries: await listEntries() });
}
