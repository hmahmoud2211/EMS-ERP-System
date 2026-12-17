import { useCurrencyOptions } from '@/features/settings';

/** The codes of the currencies in use, for an amount; one that a record has already stays. */
export function useCurrencyCodes(enabled: boolean, chosen: string | null | undefined): string[] {
  const codes = (useCurrencyOptions(enabled) ?? []).map(({ value }) => value);
  return !chosen || codes.includes(chosen) ? codes : [chosen, ...codes];
}
