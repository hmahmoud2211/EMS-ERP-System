import { normalDecimal } from '@/components';

/** The ledger keeps four decimals, so sums are exact in whole ten-thousandths. */
const SCALE = 4;
const AMOUNT = /^(\d+)(?:\.(\d{1,4}))?$/;

function toUnits(text: string): bigint {
  const match = AMOUNT.exec(normalDecimal(text));
  if (!match) return BigInt(0); // Still being typed.
  return BigInt((match[1] ?? '') + (match[2] ?? '').padEnd(SCALE, '0'));
}

function toText(units: bigint): string {
  const digits = String(units).padStart(SCALE + 1, '0');
  return `${digits.slice(0, -SCALE)}.${digits.slice(-SCALE)}`;
}

export interface LedgerLine {
  side: 'debit' | 'credit';
  money: { amount: string; currency: string };
}

export interface CurrencyTotals {
  currency: string;
  debit: string;
  credit: string;
}

/** What an entry's lines come to in each of their currencies, exactly (Rule §13): the sums are
 * made of whole units, never of floats. */
export function totalsOf(lines: readonly LedgerLine[]): CurrencyTotals[] {
  const sums = new Map<string, { debit: bigint; credit: bigint }>();
  for (const { side, money } of lines) {
    const sum = sums.get(money.currency) ?? { debit: BigInt(0), credit: BigInt(0) };
    sum[side] += toUnits(money.amount);
    sums.set(money.currency, sum);
  }
  return [...sums].map(([currency, { debit, credit }]) => ({
    currency,
    debit: toText(debit),
    credit: toText(credit),
  }));
}

/** How far apart two sides are, or null when they balance. */
export function differenceOf({ debit, credit }: CurrencyTotals): string | null {
  const [more, less] = [toUnits(debit), toUnits(credit)];
  if (more === less) return null;
  return toText(more > less ? more - less : less - more);
}
