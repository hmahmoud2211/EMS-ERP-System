import { useEffect } from 'react';

import { usePreferencesStore } from '@/stores/preferencesStore';

import { applyDirection, applySystemLanguage } from './direction';
import { useLanguage } from './useLanguage';

/**
 * Keeps the system's side on the app's language, for the next start: the layout direction always
 * (D-008), and the language itself once the user has chosen one.
 */
export function useNativeLanguage(): void {
  const language = useLanguage();
  const chosen = usePreferencesStore((state) => state.language);
  useEffect(() => {
    applyDirection(language);
    if (chosen) applySystemLanguage(chosen);
  }, [language, chosen]);
}
