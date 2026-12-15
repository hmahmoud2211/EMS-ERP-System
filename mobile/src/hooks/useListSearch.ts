import { useState } from 'react';

import { useDebouncedValue } from './useDebouncedValue';

export interface ListSearch {
  search: string;
  setSearch: (text: string) => void;
  term: string;
  filtered: boolean;
  clear: () => void;
}

/**
 * A list's search box (DESIGN_SYSTEM §9): what is typed, and the trimmed `term` the list asks the
 * API for once typing pauses. `filtered` switches the empty state to "no results".
 */
export function useListSearch(): ListSearch {
  const [search, setSearch] = useState('');
  const term = useDebouncedValue(search.trim());
  return { search, setSearch, term, filtered: term !== '', clear: () => setSearch('') };
}
