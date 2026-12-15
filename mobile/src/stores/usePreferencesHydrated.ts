import { useSyncExternalStore } from 'react';

import { usePreferencesStore } from './preferencesStore';

const subscribe = (onChange: () => void) => usePreferencesStore.persist.onFinishHydration(onChange);
const hydrated = () => usePreferencesStore.persist.hasHydrated();

/** Whether the saved preferences have been read, so the first frame already uses them. */
export function usePreferencesHydrated(): boolean {
  return useSyncExternalStore(subscribe, hydrated);
}
