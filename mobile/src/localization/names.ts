import type { Language } from './languages';
import { NOT_AVAILABLE } from './format';

/** A bilingual name in the interface language, else the other one (D-004's `*_en`/`*_ar` pairs). */
export function localizedName(
  english: string | null | undefined,
  arabic: string | null | undefined,
  language: Language,
): string {
  const [first, second] = language === 'ar' ? [arabic, english] : [english, arabic];
  return first || second || NOT_AVAILABLE;
}
