import type { TFunction } from 'i18next';
import { z } from 'zod';

import { type DecimalDigits, isPositiveDecimal } from '@/validation/decimals';

/** An amount of money, as the ledger stores it. */
export const AMOUNT: DecimalDigits = { whole: 15, decimals: 4 };
export const RATE: DecimalDigits = { whole: 10, decimals: 8 };

export const rateField = (t: TFunction) =>
  z.string().refine((text) => isPositiveDecimal(text, RATE), t('finance.validation.rate'));
