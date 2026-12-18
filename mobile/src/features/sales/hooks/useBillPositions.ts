import { useMemo } from 'react';

import type { SelectOption } from '@/components';
import { useFormatters } from '@/localization';

/** The places that one of `count` parts of a bill may take, from the first. */
export function useBillPositions(count: number): SelectOption[] {
  const format = useFormatters();
  return useMemo(
    () =>
      Array.from({ length: count }, (_, index) => ({
        value: String(index + 1),
        label: format.number(index + 1),
      })),
    [count, format],
  );
}

/** What a change of a bill answers with holds the part it changed: found by id, or new and last. */
export function partOf<Part extends { id: string }>(parts: readonly Part[], id?: string): Part {
  const found = id === undefined ? parts.at(-1) : parts.find((part) => part.id === id);
  if (!found) throw new Error('The bill of quantities came back without it.');
  return found;
}
