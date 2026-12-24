import type { Path } from 'react-hook-form';

import { MAX_LINES } from '../constants/stock';
import type { StockValues } from '../schemas/stockSchema';

const LINE_FIELDS = [
  ...(['stock_id', 'product_id', 'location_id', 'to_location_id', 'quantity'] as const),
  ...(['lot_number', 'serial_numbers', 'expires_on', 'unit_cost'] as const),
];

/** The form's fields the API may name in its errors, once `stockField` has renamed them. */
export const STOCK_API_NAMES: Path<StockValues>[] = [
  ...(['warehouse_id', 'to_warehouse_id', 'reason', 'note', 'lines'] as const),
  ...Array.from({ length: MAX_LINES }, (_, index) =>
    LINE_FIELDS.map((field) => `lines.${index}.${field}` as const),
  ).flat(),
];

const LINE = /^lines\.(\d+)\.([a-z_]+)/;

/**
 * The form's field for one the API names. What is taken out is chosen as one thing, so whatever is
 * wrong with its product, its bin, or its lot shows there; and a serial number is its own quantity.
 */
export function stockField(values: StockValues, seesCosts: boolean) {
  return (name: string): string => {
    const [, index = '', field = ''] = LINE.exec(name) ?? [];
    const line = values.lines[Number(index)];
    if (index === '' || !line) return name;
    const at = (shown: (typeof LINE_FIELDS)[number]) => `lines.${index}.${shown}`;
    const serial = line.product?.tracking === 'serial';
    if (field === 'to_location_id') return at('to_location_id');
    if (field === 'quantity' || field === 'counted_quantity') {
      return at(!serial ? 'quantity' : line.way === 'in' ? 'serial_numbers' : 'stock_id');
    }
    if (line.way === 'out') return at('stock_id');
    if (field === 'serial_number' || field === 'serial_numbers') return at('serial_numbers');
    // Whoever doesn't see the costs has no field for one.
    if (field === 'unit_cost' && !seesCosts) return at('product_id');
    return name;
  };
}
