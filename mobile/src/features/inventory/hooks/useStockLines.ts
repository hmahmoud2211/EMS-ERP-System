import { useState } from 'react';
import { type Control, useFieldArray, useFormState, useWatch } from 'react-hook-form';

import { MAX_LINES } from '../constants/stock';
import type { StockLineValues, StockValues } from '../schemas/stockSchema';
import { emptyLine } from '../utils/stockValues';

/** A stock form's lines: one open at a time, the others as rows. A new form opens its first. */
export function useStockLines(control: Control<StockValues>, way: StockLineValues['way']) {
  const { fields, append, remove } = useFieldArray({ control, name: 'lines' });
  const lines = useWatch({ control, name: 'lines' });
  const { errors } = useFormState({ control, name: 'lines' });
  const [opened, setOpened] = useState<number | null>(() => (lines[0]?.product ? null : 0));
  return {
    rows: fields.map((field, index) => ({
      key: field.id,
      index,
      line: lines[index] ?? field,
      invalid: errors.lines?.[index] !== undefined,
      opened: index === opened,
      open: () => setOpened(index),
      remove: () => {
        setOpened(null);
        remove(index);
      },
    })),
    close: () => setOpened(null),
    add:
      fields.length < MAX_LINES
        ? () => {
            setOpened(fields.length);
            append(emptyLine(way), { shouldFocus: false });
          }
        : null,
    error: errors.lines?.root?.message ?? errors.lines?.message,
  };
}
export type StockRow = ReturnType<typeof useStockLines>['rows'][number];
