import type { UseFormReturn } from 'react-hook-form';
import { useWatch } from 'react-hook-form';

import type { StockLineValues, StockValues } from '../schemas/stockSchema';
import { emptyLine } from '../utils/stockValues';
import { useStockSources } from './useStockSources';

/** The warehouses of a stock form. Its lines name bins and what is in them, so another warehouse
 * starts them again. */
export function useStockPlaces(
  { control, setValue }: Pick<UseFormReturn<StockValues>, 'control' | 'setValue'>,
  way: StockLineValues['way'],
) {
  const source = useStockSources().warehouses;
  const [from, to] = useWatch({ control, name: ['warehouse_id', 'to_warehouse_id'] });
  const lines = useWatch({ control, name: 'lines' });
  return {
    source,
    from,
    to,
    onFrom: () => setValue('lines', [emptyLine(way)]),
    onTo: () =>
      setValue(
        'lines',
        lines.map((line) => ({ ...line, to_location_id: null, to_location_name: '' })),
      ),
  };
}
