import type { TFunction } from 'i18next';
import { z } from 'zod';

import { compareDecimals, normalDecimal } from '@/components';
import { isDecimal } from '@/validation/decimals';
import {
  emailField,
  optionalText,
  phoneField,
  requiredText,
  requireOneName,
} from '@/validation/fields';

import { AMOUNT } from '../utils/money';

/** An estimated value that may stay empty, and the currency it is in. */
const money = (t: TFunction) =>
  z
    .object({
      amount: z
        .string()
        .refine((text) => text.trim() === '' || isDecimal(text, AMOUNT), t('crm.validation.value')),
      currency: z.string(),
    })
    .refine(({ amount, currency }) => amount.trim() === '' || currency !== '', {
      path: ['currency'],
      message: t('crm.validation.currency'),
    });

const isPercent = (text: string) =>
  isDecimal(text, { whole: 3, decimals: 2 }) && compareDecimals(normalDecimal(text), '100') !== 1;

/** From 0 to 100, with two decimals at most. */
const percent = (t: TFunction) =>
  z
    .string()
    .refine((text) => text.trim() === '' || isPercent(text), t('crm.validation.probability'));

/** `LeadCreate` and `LeadUpdate`. */
export function createLeadSchema(t: TFunction) {
  return z
    .object({
      subject: requiredText(t, 200),
      customer_id: z.string().nullable(),
      company_name: optionalText(t, 200),
      contact_name: optionalText(t, 200),
      job_title: optionalText(t, 100),
      phone: phoneField(t),
      email: emailField(t, { required: false }),
      city: optionalText(t, 100),
      source_id: z.string().nullable(),
      value: money(t),
      owner_user_id: z.string().nullable(),
      notes: optionalText(t, 4000),
    })
    .superRefine(
      ({ customer_id: customer, company_name: company, contact_name: person }, context) => {
        if (customer === null && company === '' && person === '') {
          const message = t('crm.validation.leadName');
          context.addIssue({ code: 'custom', path: ['company_name'], message });
        }
      },
    );
}
export type LeadValues = z.infer<ReturnType<typeof createLeadSchema>>;

/** `LeadQualify`. */
export function createQualifySchema(t: TFunction) {
  return z.object({
    /** None: the lead becomes a new customer. */
    customer_id: z.string().nullable(),
    title: requiredText(t, 200),
    stage_id: z.string().nullable(),
    expected_close_on: z.string().nullable(),
  });
}
export type QualifyValues = z.infer<ReturnType<typeof createQualifySchema>>;

/** `OpportunityCreate` and `OpportunityUpdate`. */
export function createOpportunitySchema(t: TFunction) {
  return z
    .object({
      title: requiredText(t, 200),
      customer_id: z.string().nullable(),
      /** Empty for nobody in particular. */
      contact_id: z.string(),
      stage_id: z.string().nullable(),
      value: money(t),
      /** Empty for a new one: as likely as its stage says. */
      probability: percent(t),
      expected_close_on: z.string().nullable(),
      source_id: z.string().nullable(),
      owner_user_id: z.string().nullable(),
      description: optionalText(t, 4000),
    })
    .refine(({ customer_id: customer }) => customer !== null, {
      path: ['customer_id'],
      message: t('validation.required'),
    });
}
export type OpportunityValues = z.infer<ReturnType<typeof createOpportunitySchema>>;

/** `StageCreate` and `StageUpdate`. */
export function createStageSchema(t: TFunction) {
  return z
    .object({
      name_en: optionalText(t, 100),
      name_ar: optionalText(t, 100),
      outcome: z.enum(['open', 'won', 'lost']),
      probability: percent(t),
      active: z.boolean(),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'))
    .refine(({ outcome, probability }) => outcome !== 'open' || probability.trim() !== '', {
      path: ['probability'],
      message: t('validation.required'),
    });
}
export type StageValues = z.infer<ReturnType<typeof createStageSchema>>;

/** `CatalogCreate` and `CatalogUpdate`. */
export function createEntrySchema(t: TFunction) {
  return z
    .object({ name_en: optionalText(t, 100), name_ar: optionalText(t, 100), active: z.boolean() })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type EntryValues = z.infer<ReturnType<typeof createEntrySchema>>;
