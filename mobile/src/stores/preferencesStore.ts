import { create } from 'zustand';
import { persist } from 'zustand/middleware';

import type { DigitStyle, Language } from '@/localization/languages';
import { preferencesStorage } from '@/storage/preferencesStorage';
import type { ThemePreference } from '@/theme';

interface PreferencesState {
  themePreference: ThemePreference;
  /** Null until the user chooses: the device's language applies. */
  language: Language | null;
  digits: DigitStyle;
  setThemePreference: (preference: ThemePreference) => void;
  setLanguage: (language: Language) => void;
  setDigits: (digits: DigitStyle) => void;
}

/** The user's device preferences, kept across launches (Rule §7). */
export const usePreferencesStore = create<PreferencesState>()(
  persist(
    (set) => ({
      themePreference: 'system',
      language: null,
      digits: 'latn',
      setThemePreference: (themePreference) => set({ themePreference }),
      setLanguage: (language) => set({ language }),
      setDigits: (digits) => set({ digits }),
    }),
    {
      name: 'ems.preferences',
      version: 1,
      storage: preferencesStorage,
      partialize: ({ themePreference, language, digits }) => ({
        themePreference,
        language,
        digits,
      }),
    },
  ),
);

/** Writes the preferences now, before a reload that would cut a background write short. */
export async function savePreferencesNow(): Promise<void> {
  const { storage, name, partialize, version } = usePreferencesStore.persist.getOptions();
  if (!storage || !name || !partialize) return;
  await storage.setItem(name, { state: partialize(usePreferencesStore.getState()), version });
}
