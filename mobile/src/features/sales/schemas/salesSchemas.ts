import type { TFunction } from 'i18next';
import { z } from 'zod';

import { compareDecimals, normalDecimal } from '@/components';
import { isZeroDecimal } from '@/utils/decimals';
import { isDecimal } from '@/validation/decimals';
import { optionalText, requiredText } from '@/validation/fields';

// The API's limits (`app.modules.sales.schemas`), so most mistakes show before sending.
const PERCENT = { whole: 3, decimals: 2 } as const;
const AMOUNT = { whole: 15, decimals: 4 } as const;
const QUANTITY = { whole: 14, decimals: 4 } as const;
const TITLE_MAX = 200;
const TERMS_MAX = 2000;
const NOTES_MAX = 4000;
const DESCRIPTION_MAX = 1000;
const UNIT_MAX = 20;
export const ANSWER_MAX = 1000;

/** From 0 to 100, with two decimals at most. */
export const isPercent = (text: string) =>
  isDecimal(text, PERCENT) && compareDecimals(normalDecimal(text), '100') !== 1;
const isAmount = (text: string) => isDecimal(text, AMOUNT);
const isQuantity = (text: string) =>
  isDecimal(text, QUANTITY) && !isZeroDecimal(normalDecimal(text));

/** Empty, or right by `check`. */
const optionalNumber = (check: (text: string) => boolean, message: string) =>
  z.string().refine((text) => text.trim() === '' || check(text), message);

/** `QuotationCreate` and `QuotationUpdate`. A discount is a percentage or an amount, never both. */
export function createQuotationSchema(t: TFunction) {
  return z
    .object({
      title: requiredText(t, TITLE_MAX),
      customer_id: z.string().nullable(),
      opportunity_id: z.string().nullable(),
      /** Empty for nobody in particular. */
      contact_id: z.string(),
      currency_code: z.string().min(1, t('validation.required')),
      owner_user_id: z.string().nullable(),
      valid_until: z.string().nullable(),
      discount: z.enum(['none', 'percent', 'amount']),
      discount_percent: z.string(),
      discount_amount: z.string(),
      tax_percent: optionalNumber(isPercent, t('sales.validation.percent')),
      payment_terms: optionalText(t, TERMS_MAX),
      delivery_terms: optionalText(t, TERMS_MAX),
      notes: optionalText(t, NOTES_MAX),
    })
    .superRefine((values, context) => {
      const wrong = (path: string, message: string) =>
        context.addIssue({ code: 'custom', path: [path], message });
      if (values.customer_id === null) wrong('customer_id', t('validation.required'));
      if (values.discount === 'percent' && !isPercent(values.discount_percent)) {
        wrong('discount_percent', t('sales.validation.percent'));
      }
      if (values.discount === 'amount' && !isAmount(values.discount_amount)) {
        wrong('discount_amount', t('sales.validation.amount'));
      }
    });
}
export type QuotationValues = z.infer<ReturnType<typeof createQuotationSchema>>;

/** `SectionCreate` and `SectionUpdate`. */
export function createSectionSchema(t: TFunction) {
  return z.object({
    title: requiredText(t, TITLE_MAX),
    /** From 1; empty for a new one, which goes last. */
    position: z.string(),
  });
}
export type SectionValues = z.infer<ReturnType<typeof createSectionSchema>>;

/** `LineCreate` and `LineUpdate`: what is offered, how much of it, and at what price. */
export function createLineSchema(t: TFunction) {
  return z.object({
    section_id: z.string().min(1, t('validation.required')),
    kind: z.enum([
      'equipment',
      'labor',
      'installation',
      'engineering',
      'subcontractor',
      'shipping_customs',
      'other',
    ]),
    description: requiredText(t, DESCRIPTION_MAX),
    unit: requiredText(t, UNIT_MAX),
    quantity: z.string().refine(isQuantity, t('sales.validation.quantity')),
    unit_price: z.string().refine(isAmount, t('sales.validation.amount')),
    /** For whoever sees costs; empty until it is known. */
    unit_cost: optionalNumber(isAmount, t('sales.validation.amount')),
    /** In its section, from 1; empty for a new one, which goes last. */
    position: z.string(),
  });
}
export type LineValues = z.infer<ReturnType<typeof createLineSchema>>;

/** `QuotationSend` and `QuotationAnswer`: the day it happened, not after today, and what the
 * customer said. Only the step's own fields are sent. */
export function createStepSchema(t: TFunction) {
  return z.object({
    sent_on: z.string().nullable(),
    answered_on: z.string().nullable(),
    note: optionalText(t, ANSWER_MAX),
  });
}
export type StepValues = z.infer<ReturnType<typeof createStepSchema>>;
