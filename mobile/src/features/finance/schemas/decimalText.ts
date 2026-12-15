import type { TFunction } from 'i18next';
import { z } from 'zod';

import { compareDecimals, normalDecimal } from '@/components';

interface Digits {
  /** The most digits before the point, and after it, that the API stores. */
  whole: number;
  decimals: number;
}

/** A decimal as typed, in either kind of digits, zero or more and no finer than the API stores.
 * It stays text all the way: money is never a float (Rule §13). */
export function isDecimal(text: string, { whole, decimals }: Digits): boolean {
  const shape = new RegExp(`^\\d{1,${whole}}(\\.\\d{1,${decimals}})?$`);
  return shape.test(normalDecimal(text));
}

export function isPositiveDecimal(text: string, digits: Digits): boolean {
  return isDecimal(text, digits) && compareDecimals(normalDecimal(text), '0') === 1;
}

/** An amount of money, as the ledger stores it. */
export const AMOUNT: Digits = { whole: 15, decimals: 4 };
export const RATE: Digits = { whole: 10, decimals: 8 };

export const rateField = (t: TFunction) =>
  z.string().refine((text) => isPositiveDecimal(text, RATE), t('finance.validation.rate'));

/** A stored decimal without the zeros that only fill its scale: "50.12500000" as "50.125". */
export function plainDecimal(text: string): string {
  return text.includes('.') ? text.replace(/0+$/, '').replace(/\.$/, '') : text;
}
