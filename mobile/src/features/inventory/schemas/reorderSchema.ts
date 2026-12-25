import type { TFunction } from 'i18next';
import { z } from 'zod';

import { compareDecimals, normalDecimal } from '@/components';
import { isDecimal } from '@/validation/decimals';
import { QUANTITY, quantityProblem } from '@/validation/quantities';

/** `ReorderRuleCreate` and `ReorderRuleUpdate`. The product and the warehouse are chosen once. How
 * finely the product is counted is the API's to check. */
export function createReorderSchema(t: TFunction) {
  const chosen = z
    .string()
    .nullable()
    .refine((id) => Boolean(id), t('validation.choose'));
  /** Zero is one: it is ordered once none is left. */
  const level = z
    .string()
    .refine((text) => isDecimal(text, QUANTITY), t('inventory.reorder.levelProblem'));
  return z
    .object({
      product_id: chosen,
      warehouse_id: chosen,
      minimum_quantity: level,
      reorder_point: level,
      reorder_quantity: z.string(),
    })
    .superRefine((values, context) => {
      const wrong = (path: string, message: string) =>
        context.addIssue({ code: 'custom', path: [path], message });
      const [least, point] = [values.minimum_quantity, values.reorder_point].map(normalDecimal);
      if (compareDecimals(point!, least!) === -1) {
        wrong('reorder_point', t('inventory.reorder.pointProblem'));
      }
      const problem = values.reorder_quantity.trim() && quantityProblem(t, values.reorder_quantity);
      if (problem) wrong('reorder_quantity', problem);
    });
}
export type ReorderValues = z.infer<ReturnType<typeof createReorderSchema>>;
