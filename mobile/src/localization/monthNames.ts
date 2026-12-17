import { useMemo } from 'react';

import type { Language } from './languages';
import { useLanguage } from './useLanguage';

/** The twelve months' names, January first. */
export function monthNames(language: Language): string[] {
  const format = new Intl.DateTimeFormat(language, { month: 'long', timeZone: 'UTC' });
  return Array.from({ length: 12 }, (_, month) => format.format(Date.UTC(2026, month, 1)));
}

/** The same in the interface language. */
export function useMonthNames(): string[] {
  const language = useLanguage();
  return useMemo(() => monthNames(language), [language]);
}
