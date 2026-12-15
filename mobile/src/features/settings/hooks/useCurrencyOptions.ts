import { useMemo } from 'react';

import type { SelectOption } from '@/components';
import { useLocalizedName } from '@/localization';

import { useCurrenciesQuery } from './useSettingsQueries';

/** The currencies in use, to choose from; anyone signed in may read them. Undefined until they
 * arrive. */
export function useCurrencyOptions(enabled = true): SelectOption[] | undefined {
  const name = useLocalizedName();
  const { data } = useCurrenciesQuery(enabled);
  return useMemo(
    () =>
      data
        ?.filter((currency) => currency.is_active)
        .map((currency) => ({
          value: currency.code,
          label: currency.code,
          description: name(currency.name_en, currency.name_ar),
        })),
    [data, name],
  );
}
