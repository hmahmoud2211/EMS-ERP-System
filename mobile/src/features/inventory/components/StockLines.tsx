import type { Control, UseFormSetValue } from 'react-hook-form';

import { FormLines } from '@/components';
import { useFormLines } from '@/hooks/useFormLines';

import { MAX_LINES } from '../constants/stock';
import { useStockLineText } from '../hooks/useStockLineText';
import type { StockFormKind, StockLineValues, StockValues } from '../schemas/stockSchema';
import { emptyLine } from '../utils/stockValues';
import { StockLineFields } from './StockLineFields';

export interface StockLinesProps {
  control: Control<StockValues>;
  setValue: UseFormSetValue<StockValues>;
  kind: StockFormKind;
  /** Whether a new line takes something out or brings it in. */
  way: StockLineValues['way'];
  /** Where it is, and for a transfer where it goes. */
  warehouseId: string;
  toWarehouseId: string | null;
  seesCosts: boolean;
}

/** The lines of a stock form: each as a row that opens to be changed. */
export function StockLines({ way, ...fields }: StockLinesProps) {
  const describe = useStockLineText();
  const lines = useFormLines<StockValues, StockLineValues>(fields.control, {
    emptyLine: () => emptyLine(way),
    max: MAX_LINES,
    isStarted: ({ product }) => product !== null,
  });
  return (
    <FormLines
      lines={lines}
      describe={describe}
      renderFields={({ index, line }) => <StockLineFields {...fields} index={index} line={line} />}
    />
  );
}
