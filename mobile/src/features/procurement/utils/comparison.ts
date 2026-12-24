import { compareDecimals } from '@/components';

import type { ComparedQuotation } from '../api/purchasingApi';

/** Those with a price for every line first, each the lowest total on top; what couldn't be
 * compared, for want of a rate, goes last. */
export function inOrder(quotations: readonly ComparedQuotation[]): ComparedQuotation[] {
  return [...quotations].sort((a, b) => {
    if (a.is_complete !== b.is_complete) return a.is_complete ? -1 : 1;
    if (a.compared_total === null || b.compared_total === null) {
      return Number(a.compared_total === null) - Number(b.compared_total === null);
    }
    return compareDecimals(a.compared_total, b.compared_total) ?? 0;
  });
}
