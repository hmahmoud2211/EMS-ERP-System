import { useState } from 'react';
import { type Control, useFieldArray, useFormState, useWatch } from 'react-hook-form';

import type { EntryValues } from '../schemas/entrySchema';
import { emptyLine } from '../utils/entryValues';
import { totalsOf } from '../utils/ledgerTotals';

/** An entry's lines in its form: one open at a time, the others as rows, and what they come to as
 * they are typed. */
export function useEntryLines(control: Control<EntryValues>, base: string) {
  const { fields, append, remove } = useFieldArray({ control, name: 'lines' });
  const lines = useWatch({ control, name: 'lines' });
  const { errors } = useFormState({ control, name: 'lines' });
  const [opened, setOpened] = useState<number | null>(null);
  return {
    rows: fields.map((field, index) => ({
      key: field.id,
      index,
      line: lines[index] ?? field,
      invalid: errors.lines?.[index] !== undefined,
      opened: index === opened,
      open: () => setOpened(index),
    })),
    close: () => setOpened(null),
    remove: (index: number) => {
      setOpened(null);
      remove(index);
    },
    /** A new line opens at the end, in the last one's currency, as the two usually belong
     * together. */
    add: () => {
      setOpened(fields.length);
      append(emptyLine(lines.at(-1)?.money.currency ?? base), { shouldFocus: false });
    },
    error: errors.lines?.root?.message ?? errors.lines?.message,
    totals: totalsOf(lines),
  };
}
