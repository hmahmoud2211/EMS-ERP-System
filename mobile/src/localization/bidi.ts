// Unicode isolates: the text keeps its own direction inside a sentence in the other direction.
const LEFT_TO_RIGHT_ISOLATE = '⁦';
const RIGHT_TO_LEFT_ISOLATE = '⁧';
const POP_DIRECTIONAL_ISOLATE = '⁩';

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
