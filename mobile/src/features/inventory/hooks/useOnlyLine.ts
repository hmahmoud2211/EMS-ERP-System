import { type Control, useWatch } from 'react-hook-form';

import type { StockLineValues, StockValues } from '../schemas/stockSchema';
import { emptyLine } from '../utils/stockValues';

/** The line of a stock form that has just one, such as a reservation's. */
export function useOnlyLine(control: Control<StockValues>): StockLineValues {
  const [line] = useWatch({ control, name: 'lines' });
  return line ?? emptyLine('out');
}
