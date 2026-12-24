import type { TFunction } from 'i18next';

import { normalDecimal } from '@/components';

import { isPositiveDecimal } from './decimals';

/** The API's limits of a quantity (`numeric(19,4)`, up to a thousand million). */
export const QUANTITY = { whole: 9, decimals: 4 };

/** What is wrong with a quantity of something counted with so many decimals, or null: it is above
 * zero, and as fine as its unit. */
export function quantityProblem(
  t: TFunction,
  quantity: string,
  decimals: number = QUANTITY.decimals,
): string | null {
  // A pattern can't ask for none to nought decimals.
  const fine = isPositiveDecimal(quantity, { ...QUANTITY, decimals: Math.max(decimals, 1) });
  if (fine && !(decimals === 0 && normalDecimal(quantity).includes('.'))) return null;
  return decimals === 0 ? t('validation.wholeQuantity') : t('validation.quantity', { decimals });
}
