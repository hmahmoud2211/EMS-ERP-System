import { getCalendars, getLocales } from 'expo-localization';

import type { Direction, Script } from '@/theme';

export const LANGUAGES = ['en', 'ar'] as const;
export type Language = (typeof LANGUAGES)[number];
/** Western (0–9) or Arabic-Indic (٠–٩) digits in Arabic; a per-user setting (Q-010). */
export type DigitStyle = 'latn' | 'arab';

export const DEFAULT_LANGUAGE: Language = 'en';
export const DEFAULT_DIGITS: DigitStyle = 'latn';

export function isLanguage(value: unknown): value is Language {
  return LANGUAGES.includes(value as Language);
}

export function directionOf(language: Language): Direction {
  return language === 'ar' ? 'rtl' : 'ltr';
}

export function scriptOf(language: Language): Script {
  return language === 'ar' ? 'arabic' : 'latin';
}

/** The device's language when the app supports it, else English. */
export function deviceLanguage(): Language {
  const code = getLocales()[0]?.languageCode;
  return isLanguage(code) ? code : DEFAULT_LANGUAGE;
}

/** The device's time zone, until the user's profile sets one. */
export function deviceTimeZone(): string {
  return getCalendars()[0]?.timeZone ?? 'UTC';
}
