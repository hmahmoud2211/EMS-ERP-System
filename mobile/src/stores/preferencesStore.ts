import { create } from 'zustand';
import { persist } from 'zustand/middleware';

import { preferencesStorage } from '@/storage/preferencesStorage';
import type { ThemePreference } from '@/theme';

interface PreferencesState {
  themePreference: ThemePreference;
  setThemePreference: (preference: ThemePreference) => void;
}

/** The user's device preferences, kept across launches (Rule §7). */
export const usePreferencesStore = create<PreferencesState>()(
  persist(
    (set) => ({
      themePreference: 'system',
      setThemePreference: (themePreference) => set({ themePreference }),
    }),
    {
      name: 'ems.preferences',
      version: 1,
      storage: preferencesStorage,
      partialize: ({ themePreference }) => ({ themePreference }),
    },
  ),
);
