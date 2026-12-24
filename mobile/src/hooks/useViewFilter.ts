import { useState } from 'react';

import type { ListFilters } from '@/api';

export interface ListView {
  value: string;
  /** Translated. */
  label: string;
  filters: ListFilters;
}

/** One row of chips (`FilterBar`) over a list, each with the API's filters for it, such as "Mine"
 * beside the statuses. */
export function useViewFilter(label: string, views: readonly ListView[]) {
  const [chosen, setChosen] = useState<string | null>(null);
  const view = views.find(({ value }) => value === chosen);
  return {
    filter: { label, options: views, value: view?.value ?? null, onChange: setChosen },
    filters: view?.filters ?? {},
    filtered: view !== undefined,
    clear: () => setChosen(null),
  };
}
