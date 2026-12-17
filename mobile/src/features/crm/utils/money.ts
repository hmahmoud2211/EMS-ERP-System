import { type MoneyInput, normalDecimal } from '@/components';
import { plainDecimal } from '@/utils/decimals';

import type { Money } from '../api/crmApi';

/** The digits of an estimated value that the API stores. */
export const AMOUNT = { whole: 15, decimals: 4 } as const;

export const NO_MONEY: MoneyInput = { amount: '', currency: '' };

export function toMoneyInput(value: Money | null): MoneyInput {
  return value ? { amount: plainDecimal(value.amount), currency: value.currency } : NO_MONEY;
}

/** An estimated value goes with its currency, and without an amount there is neither. */
export function toMoneyBody({ amount, currency }: MoneyInput) {
  const given = amount.trim() !== '';
  return {
    estimated_value: given ? normalDecimal(amount) : null,
    currency_code: given ? currency : null,
  };
}
