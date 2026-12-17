import { compareDecimals, normalDecimal } from '@/components';

export interface DecimalDigits {
  /** The most digits before the point, and after it, that the API stores. */
  whole: number;
  decimals: number;
}

/** A decimal as typed, in either kind of digits, zero or more and no finer than the API stores.
 * It stays text all the way: an amount is never a float (Rule §13). */
export function isDecimal(text: string, { whole, decimals }: DecimalDigits): boolean {
  const shape = new RegExp(`^\\d{1,${whole}}(\\.\\d{1,${decimals}})?$`);
  return shape.test(normalDecimal(text));
}

export function isPositiveDecimal(text: string, digits: DecimalDigits): boolean {
  return isDecimal(text, digits) && compareDecimals(normalDecimal(text), '0') === 1;
}
