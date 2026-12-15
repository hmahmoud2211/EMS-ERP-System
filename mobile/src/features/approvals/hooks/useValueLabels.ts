import { useMemo } from 'react';

import { useLocalizedName } from '@/localization';

import type { RequestDraft } from './useRequestFormScreen';

/** The names of the people and departments a draft has chosen already, by field key. */
export function useValueLabels({ stored, names }: RequestDraft): Record<string, string> {
  const name = useLocalizedName();
  return useMemo(
    () =>
      Object.fromEntries(
        Object.entries(stored).flatMap(([key, value]) => {
          const named = typeof value === 'string' ? names[value] : undefined;
          return named ? [[key, name(named.name_en, named.name_ar)]] : [];
        }),
      ),
    [stored, names, name],
  );
}
