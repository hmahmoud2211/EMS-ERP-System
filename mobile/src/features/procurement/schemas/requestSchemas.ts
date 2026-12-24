import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredChoice } from '@/validation/choices';
import { optionalText, requiredText } from '@/validation/fields';
import { quantityProblem } from '@/validation/quantities';

import { MAX_NOTE } from '../constants/procurement';
import { priceField } from './supplierSchemas';

const unit = z.object({
  id: z.string(),
  code: z.string(),
  name_en: z.string().nullable(),
  name_ar: z.string().nullable(),
  decimal_places: z.number(),
});
const product = z.object({
  id: z.string(),
  name_en: z.string().nullable(),
  name_ar: z.string().nullable(),
  unit,
});
export type ChosenUnit = z.infer<typeof unit>;
export type ChosenProduct = z.infer<typeof product>;

/** A line names a product, or describes what isn't in the catalogue and says its unit. */
function createLineSchema(t: TFunction) {
  return z
    .object({
      kind: z.enum(['product', 'described']),
      product_id: z.string().nullable(),
      /** As it was chosen, for its name and its unit. */
      product: product.nullable(),
      description: optionalText(t, 500),
      unit_id: z.string().nullable(),
      unit: unit.nullable(),
      quantity: z.string(),
      estimated_unit_price: priceField(t, { required: false }),
      note: optionalText(t, MAX_NOTE),
    })
    .superRefine((line, context) => {
      const wrong = (field: string, message: string) =>
        context.addIssue({ code: 'custom', path: [field], message });
      const needed = t('validation.required');
      const described = line.kind === 'described';
      if (!described && !line.product_id) wrong('product_id', needed);
      if (described && line.description.trim() === '') wrong('description', needed);
      if (described && !line.unit_id) wrong('unit_id', needed);
      const counted = described ? line.unit : line.product?.unit;
      const problem = quantityProblem(t, line.quantity, counted?.decimal_places);
      if (problem) wrong('quantity', problem);
    });
}
export type RequestLineValues = z.infer<ReturnType<typeof createLineSchema>>;

/** `PurchaseRequestCreate` and `PurchaseRequestUpdate`: what it is for is chosen once. */
export function createPurchaseRequestSchema(t: TFunction) {
  return z
    .object({
      title: requiredText(t, 200),
      /** Null once it is made, as it doesn't change. */
      origin: z.enum(['department', 'warehouse']).nullable(),
      department_id: z.string().nullable(),
      warehouse_id: z.string().nullable(),
      needed_by: z.string().nullable(),
      currency_code: z.string().min(1, t('validation.choose')),
      reason: optionalText(t, 4000),
      lines: z.array(createLineSchema(t)).min(1, t('lines.none')),
    })
    .superRefine(({ origin, ...values }, context) => {
      if (origin && !values[`${origin}_id`]) {
        const message = t('validation.required');
        context.addIssue({ code: 'custom', path: [`${origin}_id`], message });
      }
    });
}
export type PurchaseRequestValues = z.infer<ReturnType<typeof createPurchaseRequestSchema>>;

/** What an approved request needs is asked of suppliers (`RfqCreate` and `RfqUpdate`). */
export function createRfqSchema(t: TFunction) {
  return z.object({
    purchase_request_id: requiredChoice(t),
    title: requiredText(t, 200),
    respond_by: z.string().nullable(),
    notes: optionalText(t, 4000),
    request_line_ids: z.array(z.string()).min(1, t('procurement.rfqs.noLines')),
    /** Only of a new one: others are asked on its page. */
    suppliers: z.array(
      z.object({ id: z.string(), label: z.string(), description: z.string().optional() }),
    ),
  });
}
export type RfqValues = z.infer<ReturnType<typeof createRfqSchema>>;

/** `RfqSupplierWrite`: empty for nobody in particular there. */
export function createAskSchema(t: TFunction) {
  return z.object({ supplier_id: requiredChoice(t), contact_id: z.string() });
}
export type AskValues = z.infer<ReturnType<typeof createAskSchema>>;
