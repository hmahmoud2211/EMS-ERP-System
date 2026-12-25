import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredChoice } from '@/validation/choices';
import { isDecimal } from '@/validation/decimals';
import { optionalText, requiredText } from '@/validation/fields';
import { quantityProblem } from '@/validation/quantities';

import { MAX_NOTE, PRICE } from '../constants/procurement';
import { daysField, priceField } from './supplierSchemas';

/** How it comes: these still change once an order is approved. */
const delivery = (t: TFunction) => ({
  /** Empty for nobody in particular. */
  contact_id: z.string(),
  expected_on: z.string().nullable(),
  shipping_method: optionalText(t, 100),
  tracking_reference: optionalText(t, 100),
});

/** One of the purchase request's lines, all of which show: one without a quantity isn't ordered
 * here. */
const lineSchema = (t: TFunction) =>
  z
    .object({
      request_line_id: z.string(),
      decimals: z.number(),
      quantity: z.string(),
      unit_price: z.string(),
      expected_on: z.string().nullable(),
      note: optionalText(t, MAX_NOTE),
    })
    .superRefine(({ quantity, unit_price: price, decimals }, context) => {
      if (quantity.trim() === '') return;
      const wrong = (path: string, message: string) =>
        context.addIssue({ code: 'custom', path: [path], message });
      const problem = quantityProblem(t, quantity, decimals);
      if (problem) wrong('quantity', problem);
      if (price.trim() === '') wrong('unit_price', t('validation.required'));
      else if (!isDecimal(price, PRICE)) {
        wrong('unit_price', t('procurement.money.decimalProblem'));
      }
    });

/** `PurchaseOrderCreate`, for an approved request without a quotation, and `PurchaseOrderUpdate`
 * until it is approved. What it is for, from whom, and in which currency is chosen once. */
export const createOrderSchema = (t: TFunction) =>
  z.object({
    purchase_request_id: requiredChoice(t),
    supplier_id: requiredChoice(t),
    currency_code: z.string().min(1, t('validation.choose')),
    title: requiredText(t, 200),
    warehouse_id: z.string().nullable(),
    delivery_address: optionalText(t, 300),
    delivery_terms: optionalText(t, 100),
    payment_terms_days: daysField(t),
    payment_terms_note: optionalText(t, 300),
    delivery_cost: priceField(t, { required: false }),
    notes: optionalText(t, 4000),
    ...delivery(t),
    lines: z
      .array(lineSchema(t))
      .refine(
        (lines) => lines.some(({ quantity }) => quantity.trim() !== ''),
        t('procurement.orders.nothing'),
      ),
  });
export type OrderValues = z.infer<ReturnType<typeof createOrderSchema>>;
export type OrderLineValues = OrderValues['lines'][number];
