import type { TFunction } from 'i18next';
import { z } from 'zod';

import {
  emailField,
  optionalText,
  phoneField,
  requiredText,
  requireOneName,
} from '@/validation/fields';

const WEBSITE = /^(https?:\/\/)?[^\s/@]+\.[^\s@]+$/;
const COUNTRY = /^[A-Za-z]{2}$/;

const matching = (t: TFunction, max: number, pattern: RegExp, message: string) =>
  optionalText(t, max).refine((text) => text === '' || pattern.test(text), message);

/** `CustomerCreate` and `CustomerUpdate`. */
export function createCustomerSchema(t: TFunction) {
  return z
    .object({
      kind: z.enum(['company', 'individual']),
      name_en: optionalText(t, 200),
      name_ar: optionalText(t, 200),
      segment_id: z.string().nullable(),
      /** None: whoever adds it. */
      owner_user_id: z.string().nullable(),
      phone: phoneField(t),
      email: emailField(t, { required: false }),
      website: matching(t, 200, WEBSITE, t('crm.validation.website')),
      address: optionalText(t, 300),
      city: optionalText(t, 100),
      country_code: matching(t, 2, COUNTRY, t('crm.validation.country')),
      tax_registration_no: optionalText(t, 50),
      commercial_registration_no: optionalText(t, 50),
      /** Empty for the organization's own. */
      currency_code: z.string(),
      notes: optionalText(t, 4000),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type CustomerValues = z.infer<ReturnType<typeof createCustomerSchema>>;

/** `ContactCreate` and `ContactUpdate`. */
export function createContactSchema(t: TFunction) {
  return z.object({
    name: requiredText(t, 200),
    job_title: optionalText(t, 100),
    mobile: phoneField(t),
    phone: phoneField(t),
    email: emailField(t, { required: false }),
    is_primary: z.boolean(),
    active: z.boolean(),
  });
}
export type ContactValues = z.infer<ReturnType<typeof createContactSchema>>;

/** `RatingCreate`. */
export function createRatingSchema(t: TFunction) {
  return z
    .object({
      score: z.string().nullable(),
      rated_on: z.string().nullable(),
      /** Empty for nobody in particular. */
      contact_id: z.string(),
      comment: optionalText(t, 1000),
    })
    .superRefine((values, context) => {
      for (const path of ['score', 'rated_on'] as const) {
        if (values[path] === null) {
          context.addIssue({ code: 'custom', path: [path], message: t('validation.required') });
        }
      }
    });
}
export type RatingValues = z.infer<ReturnType<typeof createRatingSchema>>;
