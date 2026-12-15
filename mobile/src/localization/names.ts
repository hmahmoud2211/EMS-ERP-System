import { useCallback } from 'react';

import { NOT_AVAILABLE } from './format';
import type { Language } from './languages';
import { useLanguage } from './useLanguage';

/** A bilingual name in the interface language, else the other one (D-004's `*_en`/`*_ar` pairs). */
export function localizedName(
  english: string | null | undefined,
  arabic: string | null | undefined,
  language: Language,
): string {
  const [first, second] = language === 'ar' ? [arabic, english] : [english, arabic];
  return first || second || NOT_AVAILABLE;
}

/** `localizedName` in the interface language, for lists and pickers of bilingual records. */
export function useLocalizedName(): (
  english: string | null | undefined,
  arabic: string | null | undefined,
) => string {
  const language = useLanguage();
  return useCallback((english, arabic) => localizedName(english, arabic, language), [language]);
}
