import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import type { ApiError } from '@/api';
import { useFormatters } from '@/localization';
import { plainDecimal } from '@/utils/decimals';

type Detail = ApiError['details'][number];
type LeftMessage =
  | 'procurement.orders.onlyLeft'
  | 'procurement.receipts.onlyLeft'
  | 'procurement.receipts.onlyThere';

/** Says how much is left, where the API refuses a quantity for being more. */
export function useLeftProblem(message: LeftMessage) {
  const { t } = useTranslation();
  const { decimal } = useFormatters();
  return useCallback(
    (detail: Detail) => {
      const left = detail.params?.left;
      if (left === undefined) return detail.message;
      return t(message, { quantity: decimal(plainDecimal(String(left))) });
    },
    [t, decimal, message],
  );
}
