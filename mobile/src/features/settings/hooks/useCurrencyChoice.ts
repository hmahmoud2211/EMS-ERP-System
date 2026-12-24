import { useMemo } from 'react';

import type { SelectOption } from '@/components';

import { useCurrencyOptions } from './useCurrencyOptions';

/** The currencies in use to choose from, with the one that a record has already, which may be out
 * of use by now. */
export function useCurrencyChoice(
  enabled: boolean,
  chosen: string | null | undefined,
): SelectOption[] {
  const currencies = useCurrencyOptions(enabled);
  return useMemo(() => {
    const options = currencies ?? [];
    const kept = !chosen || options.some(({ value }) => value === chosen);
    return kept ? options : [{ value: chosen, label: chosen }, ...options];
  }, [currencies, chosen]);
}
