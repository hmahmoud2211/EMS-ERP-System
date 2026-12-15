import { toWesternDigits } from '@/localization/format';

/** A typed number with Western digits and a dot, as the API takes it. */
export function normalDecimal(text: string): string {
  return toWesternDigits(text.trim()).replace(/\u066B/g, '.');
}

const DECIMAL = /^(-)?(\d+)(?:\.(\d+))?$/;

/** The order of two decimal strings, exactly: never through floats (Rule §13). */
export function compareDecimals(a: string, b: string): number | null {
  const left = DECIMAL.exec(a.trim());
  const right = DECIMAL.exec(b.trim());
  if (!left || !right) return null;
  const sign = (match: RegExpExecArray) => (match[1] && !isZero(match) ? -1 : 1);
  if (sign(left) !== sign(right)) return sign(left);
  const magnitude = compareMagnitudes(left, right);
  return sign(left) * magnitude;
}

function isZero(match: RegExpExecArray): boolean {
  return /^0+$/.test(match[2] ?? '') && /^0*$/.test(match[3] ?? '');
}

function compareMagnitudes(left: RegExpExecArray, right: RegExpExecArray): number {
  const whole = (match: RegExpExecArray) => (match[2] ?? '').replace(/^0+(?=\d)/, '');
  const [a, b] = [whole(left), whole(right)];
  if (a.length !== b.length) return a.length > b.length ? 1 : -1;
  if (a !== b) return a > b ? 1 : -1;
  const width = Math.max(left[3]?.length ?? 0, right[3]?.length ?? 0);
  const [x, y] = [(left[3] ?? '').padEnd(width, '0'), (right[3] ?? '').padEnd(width, '0')];
  return x === y ? 0 : x > y ? 1 : -1;
}
