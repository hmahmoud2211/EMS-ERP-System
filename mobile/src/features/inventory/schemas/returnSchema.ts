import type { TFunction } from 'i18next';
import { z } from 'zod';

import { isZeroDecimal } from '@/utils/decimals';
import { optionalText } from '@/validation/fields';

import { MAX_NOTE } from '../constants/stock';
import { checkQuantity } from './lineChecks';

/** `StockReturnCreate`: how much of each thing that was issued comes back, and to which bin. */
export function createReturnSchema(t: TFunction) {
  const chosen = z
    .string()
    .nullable()
    .refine((id) => Boolean(id), t('validation.choose'));
  const line = z
    .object({
      move_id: z.string(),
      decimals: z.number(),
      outstanding: z.string(),
      /** Left empty for what stays out. */
      quantity: z.string(),
    })
    .superRefine(({ quantity, decimals, outstanding }, context) => {
      if (quantity.trim() === '' || isZeroDecimal(quantity)) return;
      const unit = { decimal_places: decimals };
      const checked = {
        way: 'out' as const,
        product: { tracking: 'none' as const, unit },
        free: outstanding,
        quantity,
        lot_number: '',
        serial_numbers: '',
      };
      checkQuantity(t, checked, (path, message) =>
        context.addIssue({ code: 'custom', path: [path], message }),
      );
    });
  return z.object({
    warehouse_id: chosen,
    location_id: chosen,
    note: optionalText(t, MAX_NOTE),
    lines: z
      .array(line)
      .refine(
        (lines) => lines.some(({ quantity }) => quantity.trim() !== '' && !isZeroDecimal(quantity)),
        t('inventory.returns.nothing'),
      ),
  });
}
export type ReturnValues = z.infer<ReturnType<typeof createReturnSchema>>;
