import type { TFunction } from 'i18next';
import { z } from 'zod';

import { isDecimal } from '@/validation/decimals';
import { optionalText, requiredText } from '@/validation/fields';

import type { Tracking } from '../api/catalogueApi';
import type { StockedProduct } from '../api/stockApi';
import { type AskedReason, COST, MAX_LINES, MAX_NOTE, MAX_SERIALS } from '../constants/stock';
import { checkLabels, checkQuantity } from './lineChecks';

/** The product of a line, with what its fields depend on. */
export interface LineProduct extends StockedProduct {
  tracking: Tracking;
}

/** What a form that moves or counts stock is for. */
export type StockFormKind =
  'receipt' | 'issue' | 'transfer' | 'adjustment' | 'reservation' | 'count';

function lineSchema(t: TFunction, kind: StockFormKind) {
  return z
    .object({
      /** `out` takes something that is in stock; `in` names a product and where it goes. */
      way: z.enum(['in', 'out']),
      /** The row of the stock that is taken from, and how much of it is free. */
      stock_id: z.string().nullable(),
      free: z.string().nullable(),
      product_id: z.string().nullable(),
      product: z.custom<LineProduct>().nullable(),
      location_id: z.string().nullable(),
      location_name: z.string(),
      to_location_id: z.string().nullable(),
      to_location_name: z.string(),
      quantity: z.string(),
      lot_number: z.string().trim(),
      /** One on each line. */
      serial_numbers: z.string(),
      expires_on: z.string().nullable(),
      unit_cost: z.string(),
      reservation_id: z.string().nullable(),
    })
    .superRefine((line, context) => {
      const wrong = (path: string, message: string) =>
        context.addIssue({ code: 'custom', path: [path], message });
      if (line.way === 'out' && !line.stock_id) wrong('stock_id', t('validation.choose'));
      if (line.way === 'in' && !line.product_id) wrong('product_id', t('validation.choose'));
      if (line.way === 'in' && !line.location_id) wrong('location_id', t('validation.choose'));
      if (kind === 'transfer' && !line.to_location_id) {
        wrong('to_location_id', t('validation.choose'));
      }
      if (line.way === 'in') checkLabels(t, line, kind === 'receipt' ? MAX_SERIALS : 1, wrong);
      if (line.product?.tracking !== 'serial') checkQuantity(t, line, wrong);
      if (line.unit_cost !== '' && !isDecimal(line.unit_cost, COST)) {
        wrong('unit_cost', t('inventory.lines.costProblem'));
      }
    });
}
export type StockLineValues = z.infer<ReturnType<typeof lineSchema>>;

/** An operation, an adjustment, a reservation, or something added to a count: a warehouse, and
 * lines of what goes in or out. The last two have one line. */
export function createStockSchema(kind: StockFormKind) {
  return (t: TFunction) => {
    const chosen = (needed: boolean) =>
      z
        .string()
        .nullable()
        .refine((id) => !needed || Boolean(id), t('validation.choose'));
    return z.object({
      warehouse_id: chosen(true),
      to_warehouse_id: chosen(kind === 'transfer'),
      reason: z
        .custom<AskedReason>()
        .nullable()
        .refine((reason) => kind !== 'adjustment' || reason !== null, t('validation.choose')),
      // Nothing else says what it is kept for.
      note: kind === 'reservation' ? requiredText(t, MAX_NOTE) : optionalText(t, MAX_NOTE),
      lines: z
        .array(lineSchema(t, kind))
        .min(1, t('inventory.lines.none'))
        .max(MAX_LINES, t('validation.tooManyChoices', { max: MAX_LINES })),
    });
  };
}
export type StockValues = z.infer<ReturnType<ReturnType<typeof createStockSchema>>>;
