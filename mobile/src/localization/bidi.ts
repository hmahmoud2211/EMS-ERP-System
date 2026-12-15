import { I18nManager } from 'react-native';

// Unicode isolates: the text keeps its own direction inside a sentence in the other direction.
const LEFT_TO_RIGHT_ISOLATE = '\u2066';
const RIGHT_TO_LEFT_ISOLATE = '\u2067';
const FIRST_STRONG_ISOLATE = '\u2068';
const POP_DIRECTIONAL_ISOLATE = '\u2069';
// Invisible letters with a direction: a line that starts with one takes it.
const LEFT_TO_RIGHT_MARK = '\u200E';
const RIGHT_TO_LEFT_MARK = '\u200F';
const RIGHT_TO_LEFT_LETTER = /[\u0590-\u08FF\u200F\u2067\uFB1D-\uFDFF\uFE70-\uFEFC]/;

/** For codes, emails, URLs, phone and document numbers (DESIGN_SYSTEM §7). */
export function isolateLtr(text: string): string {
  return `${LEFT_TO_RIGHT_ISOLATE}${text}${POP_DIRECTIONAL_ISOLATE}`;
}

/**
 * For Arabic text that starts with digits or Latin letters, such as "1,234.50 EGP": without it the
 * Latin code decides the line's direction and is read first.
 */
export function isolateRtl(text: string): string {
  return `${RIGHT_TO_LEFT_ISOLATE}${text}${POP_DIRECTIONAL_ISOLATE}`;
}

/**
 * The facts of a row in one line, "REQ-2026-00001 · 15 Dec 2026", without the empty ones. Beside
 * text in the other direction each part keeps its own order, or a date would be read in pieces
 * around a Latin name; and the line runs the way the app does, whatever its first part is.
 */
export function joinDetails(parts: readonly (string | 0 | false | null | undefined)[]): string {
  const shown = parts.filter((part): part is string => Boolean(part));
  const line = shown.join(' · ');
  if (shown.length < 2 || (!I18nManager.isRTL && !RIGHT_TO_LEFT_LETTER.test(line))) return line;
  const isolated = shown.map((part) => `${FIRST_STRONG_ISOLATE}${part}${POP_DIRECTIONAL_ISOLATE}`);
  return `${I18nManager.isRTL ? RIGHT_TO_LEFT_MARK : LEFT_TO_RIGHT_MARK}${isolated.join(' · ')}`;
}
