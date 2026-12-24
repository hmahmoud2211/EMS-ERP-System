import type { TFunction } from 'i18next';
import { z } from 'zod';

import { normalDecimal } from '@/components';
import { barcodeField } from '@/validation/codes';
import { optionalText, requireOneName } from '@/validation/fields';

import { MAX_SPECIFICATIONS, PRODUCT_KINDS, TRACKINGS } from '../constants/products';

// As the API stores one: 18 digits, 6 of them after the point. A temperature may be below zero.
const NUMBER = /^-?\d{1,12}(\.\d{1,6})?$/;

/** What is known about a product: a label, and a value of one kind. */
function specificationSchema(t: TFunction) {
  return z
    .object({
      label_en: optionalText(t, 100),
      label_ar: optionalText(t, 100),
      kind: z.enum(['text', 'number', 'yes_no']),
      text: optionalText(t, 300),
      number: z.string(),
      number_unit: optionalText(t, 20),
      yes_no: z.enum(['yes', 'no']),
    })
    .superRefine(requireOneName(t, 'label_en', 'label_ar'))
    .superRefine((values, context) => {
      if (values.kind === 'text' && values.text === '') {
        context.addIssue({ code: 'custom', path: ['text'], message: t('validation.required') });
      }
      if (values.kind === 'number' && !NUMBER.test(normalDecimal(values.number))) {
        const message = t('inventory.specifications.numberProblem');
        context.addIssue({ code: 'custom', path: ['number'], message });
      }
    });
}
export type SpecificationValues = z.infer<ReturnType<typeof specificationSchema>>;

/** `ProductCreate` and `ProductUpdate`. */
export function createProductSchema(t: TFunction) {
  const chosen = z
    .string()
    .nullable()
    .refine((id) => Boolean(id), t('validation.choose'));
  return z
    .object({
      kind: z.enum(PRODUCT_KINDS),
      name_en: optionalText(t, 200),
      name_ar: optionalText(t, 200),
      category_id: chosen,
      unit_id: chosen,
      tracking: z.enum(TRACKINGS),
      manufacturer_id: z.string().nullable(),
      brand: optionalText(t, 100),
      model_number: optionalText(t, 100),
      part_number: optionalText(t, 100),
      barcode: barcodeField(t, { required: false }),
      description: optionalText(t, 4000),
      specifications: z.array(specificationSchema(t)).max(MAX_SPECIFICATIONS),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type ProductValues = z.infer<ReturnType<typeof createProductSchema>>;

/** A barcode typed to find its product. */
export const createBarcodeSchema = (t: TFunction) => z.object({ barcode: barcodeField(t) });
