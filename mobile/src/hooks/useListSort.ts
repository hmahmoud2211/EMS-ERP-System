import { useState } from 'react';

import type { TranslationKey } from '@/localization';

export interface SortChoice {
  /** Translated with the screen's language: `sort.by.<key>`. */
  key: string;
  label: TranslationKey;
  /** The API's `sort`, such as `-created_at`; none for the order it answers in by itself. */
  sort?: string;
}

export interface ListSort {
  choices: readonly SortChoice[];
  chosen: SortChoice;
  choose: (key: string) => void;
}

/** A list's order: the first choice is the API's own, so nothing is sent for it. `filters` goes
 * into the list's query, so the API sorts and the next pages follow on. */
export function useListSort(choices: readonly [SortChoice, ...SortChoice[]]) {
  const [key, setKey] = useState(choices[0].key);
  const chosen = choices.find((choice) => choice.key === key) ?? choices[0];
  const sort: ListSort = { choices, chosen, choose: setKey };
  return { sort, filters: chosen.sort ? { sort: chosen.sort } : {} };
}
