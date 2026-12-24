import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredChoice, requireOrder } from '@/validation/choices';
import { countryField, websiteField } from '@/validation/codes';
import { isDecimal } from '@/validation/decimals';
import {
  codeField,
  emailField,
  optionalText,
  phoneField,
  requireOneName,
  wholeNumber,
} from '@/validation/fields';

import { DAYS, PRICE, QUANTITY, SCORE_PARTS } from '../constants/procurement';

/** A number of days, which may stay unknown. */
export const daysField = (t: TFunction) => wholeNumber(t, DAYS.min, DAYS.max, { optional: true });

/** An amount of zero or more; `required: false` lets it stay empty. */
export const priceField = (t: TFunction, { required = true } = {}) =>
  z
    .string()
    .refine(
      (text) => (text.trim() === '' ? !required : isDecimal(text, PRICE)),
      t('procurement.money.decimalProblem'),
    );

/** `SupplierCreate` and `SupplierUpdate`. */
export function createSupplierSchema(t: TFunction) {
  return z
    .object({
      name_en: optionalText(t, 200),
      name_ar: optionalText(t, 200),
      /** With their names, as the picker shows them. */
      categories: z.array(
        z.object({ id: z.string(), label: z.string(), description: z.string().optional() }),
      ),
      phone: phoneField(t),
      email: emailField(t, { required: false }),
      website: websiteField(t),
      address: optionalText(t, 300),
      city: optionalText(t, 100),
      country_code: countryField(t, { required: false }),
      tax_registration_no: optionalText(t, 50),
      commercial_registration_no: optionalText(t, 50),
      /** Empty for none in particular. */
      currency_code: z.string(),
      payment_terms_days: daysField(t),
      payment_terms_note: optionalText(t, 300),
      lead_time_days: daysField(t),
      notes: optionalText(t, 4000),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type SupplierValues = z.infer<ReturnType<typeof createSupplierSchema>>;

/** `SupplierCategoryCreate` and `SupplierCategoryUpdate`. */
export function createSupplierCategorySchema(t: TFunction) {
  return z
    .object({ code: codeField(t), name_en: optionalText(t, 200), name_ar: optionalText(t, 200) })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type SupplierCategoryValues = z.infer<ReturnType<typeof createSupplierCategorySchema>>;

/** `SupplierEvaluationCreate`. */
export function createEvaluationSchema(t: TFunction) {
  const score = requiredChoice(t);
  return z.object({
    evaluated_on: requiredChoice(t),
    ...({ quality: score, delivery: score, price: score, service: score } satisfies Record<
      (typeof SCORE_PARTS)[number],
      typeof score
    >),
    comment: optionalText(t, 1000),
  });
}
export type EvaluationValues = z.infer<ReturnType<typeof createEvaluationSchema>>;

/** `SupplierPriceCreate` and `SupplierPriceUpdate`: whose, of what, and in which currency is
 * chosen once. */
export function createPriceSchema(t: TFunction) {
  return z
    .object({
      supplier_id: requiredChoice(t),
      product_id: requiredChoice(t),
      supplier_part_number: optionalText(t, 100),
      unit_price: priceField(t),
      currency_code: z.string().min(1, t('validation.choose')),
      /** Empty: whatever the quantity. */
      min_quantity: z
        .string()
        .refine(
          (text) => text.trim() === '' || isDecimal(text, QUANTITY),
          t('procurement.money.quantityProblem'),
        ),
      lead_time_days: daysField(t),
      valid_from: requiredChoice(t),
      valid_until: z.string().nullable(),
    })
    .superRefine(requireOrder(t, 'valid_from', ['valid_until']));
}
export type PriceValues = z.infer<ReturnType<typeof createPriceSchema>>;
