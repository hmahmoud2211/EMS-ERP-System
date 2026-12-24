import type { StockLineValues } from '../schemas/stockSchema';
import { LineProductFields } from './LineProductFields';
import { LineQuantityFields } from './LineQuantityFields';
import { LineStockFields } from './LineStockFields';
import type { StockLinesProps } from './StockLines';

export interface StockLineFieldsProps extends Omit<StockLinesProps, 'way'> {
  index: number;
  line: StockLineValues;
}

/** The line being written: what is taken out of the stock, or what comes in and where to. */
export function StockLineFields(props: StockLineFieldsProps) {
  return (
    <>
      {props.line.way === 'out' ? <LineStockFields {...props} /> : <LineProductFields {...props} />}
      <LineQuantityFields {...props} />
    </>
  );
}
