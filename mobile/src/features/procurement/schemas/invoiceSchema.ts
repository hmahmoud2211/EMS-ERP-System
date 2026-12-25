import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredChoice, requiredOneOf, requireOrder } from '@/validation/choices';
import { isDecimal, isPercent } from '@/validation/decimals';
import { optionalText, requiredText } from '@/validation/fields';
import { quantityProblem } from '@/validation/quantities';

import { CHARGE_KINDS, MAX_NOTE, PRICE, SPREAD_BASES } from '../constants/procurement';
import { priceField } from './supplierSchemas';

/** One of the order's lines, all of which show: one without a quantity isn't billed here. */
const goodsSchema = (t: TFunction) =>
  z
    .object({
      order_line_id: z.string(),
      decimals: z.number(),
      quantity: z.string(),
      unit_price: z.string(),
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

const chargeSchema = (t: TFunction) =>
  z.object({
    kind: requiredOneOf(t, CHARGE_KINDS),
    amount: priceField(t),
    description: optionalText(t, MAX_NOTE),
  });

/** `SupplierInvoiceCreate`, as the paper says: for an order, or for charges alone. */
export const createInvoiceSchema = (t: TFunction) =>
  z
    .object({
      supplier_invoice_no: requiredText(t, 100),
      supplier_id: requiredChoice(t),
      currency_code: z.string().min(1, t('validation.choose')),
      invoice_date: requiredChoice(t),
      due_date: z.string().nullable(),
      goods: z.array(goodsSchema(t)),
      /** The charges beside the goods, named as `useFormLines` takes them. */
      lines: z.array(chargeSchema(t)),
      tax_total: priceField(t),
      total: priceField(t),
      note: optionalText(t, MAX_NOTE),
    })
    .superRefine(requireOrder(t, 'invoice_date', ['due_date']))
    .superRefine(({ goods, lines }, context) => {
      if (lines.length > 0 || goods.some(({ quantity }) => quantity.trim() !== '')) return;
      const message = t('procurement.invoices.nothing');
      context.addIssue({ code: 'custom', path: [goods.length > 0 ? 'goods' : 'lines'], message });
    });
export type InvoiceValues = z.infer<ReturnType<typeof createInvoiceSchema>>;
export type ChargeValues = InvoiceValues['lines'][number];

/** `ChargesSpread`: over which deliveries, and by what. */
export const createSpreadSchema = (t: TFunction) =>
  z.object({
    receipts: z
      .array(z.object({ id: z.string(), label: z.string(), description: z.string().optional() }))
      .min(1, t('validation.choose')),
    basis: z.enum(SPREAD_BASES),
  });
export type SpreadValues = z.infer<ReturnType<typeof createSpreadSchema>>;

/** `ProcurementSettingsUpdate`. */
export const createTolerancesSchema = (t: TFunction) => {
  const percent = z.string().refine(isPercent, t('procurement.tolerances.problem'));
  return z.object({ quantity_tolerance_percent: percent, price_tolerance_percent: percent });
};
export type TolerancesValues = z.infer<ReturnType<typeof createTolerancesSchema>>;
