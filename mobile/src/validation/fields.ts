import type { TFunction } from 'i18next';
import { z } from 'zod';

import { toWesternDigits } from '@/localization';

// The API's own formats (`app.shared.schemas.fields`), so most mistakes show before sending.
const CODE = /^[A-Za-z0-9][A-Za-z0-9._-]*$/;
const SYSTEM_CODE = /^[a-z][a-z0-9_]{1,59}$/;
const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const PHONE = /^\+?[0-9 ()-]{5,30}$/;

/** Text the user must fill in, trimmed. */
export function requiredText(t: TFunction, max: number) {
  return z
    .string()
    .trim()
    .min(1, t('validation.required'))
    .max(max, t('validation.tooLong', { max }));
}

/** Text that may stay empty, trimmed; `orNull` sends an empty one as null. */
export function optionalText(t: TFunction, max: number) {
  return z.string().trim().max(max, t('validation.tooLong', { max }));
}

/** A record's code, such as a branch's or a department's: `^[A-Za-z0-9][A-Za-z0-9._-]*$`. */
export function codeField(t: TFunction, max = 20) {
  return requiredText(t, max).regex(CODE, t('validation.code'));
}

/** A code the system itself goes by, such as a workflow's: `^[a-z][a-z0-9_]{1,59}$`. */
export function systemCodeField(t: TFunction) {
  return requiredText(t, 60).regex(SYSTEM_CODE, t('validation.systemCode'));
}

/** An email address; `required: false` lets it stay empty. */
export function emailField(t: TFunction, { required = true } = {}) {
  const field = optionalText(t, 254);
  return required
    ? field.min(1, t('validation.required')).regex(EMAIL, t('validation.email'))
    : field.refine((value) => value === '' || EMAIL.test(value), t('validation.email'));
}

/** A phone number: digits, spaces, ( ) -, and a leading +. It may stay empty unless `required`. */
export function phoneField(t: TFunction, { required = false } = {}) {
  const field = optionalText(t, 30);
  return required
    ? field.min(1, t('validation.required')).regex(PHONE, t('validation.phone'))
    : field.refine((value) => value === '' || PHONE.test(value), t('validation.phone'));
}

/** A record named in English, Arabic, or both: at least one of the two (DATABASE_SCHEMA §3). */
export function requireOneName<Values extends Record<string, unknown>>(
  t: TFunction,
  english: keyof Values & string,
  arabic: keyof Values & string,
) {
  return (values: Values, context: z.RefinementCtx) => {
    if (values[english] === '' && values[arabic] === '') {
      context.addIssue({ code: 'custom', path: [english], message: t('validation.oneName') });
    }
  };
}

/** A form's empty text as the API's null. */
export function orNull(value: string): string | null {
  const trimmed = value.trim();
  return trimmed === '' ? null : trimmed;
}

const WHOLE = /^\d+$/;

/** A whole number as typed, in either kind of digits, within a range the API accepts. */
export function wholeNumber(t: TFunction, min: number, max: number, { optional = false } = {}) {
  return z.string().refine(
    (text) => {
      const digits = toWesternDigits(text.trim());
      if (digits === '') return optional;
      return WHOLE.test(digits) && Number(digits) >= min && Number(digits) <= max;
    },
    t('validation.range', { min, max }),
  );
}

/** A `wholeNumber` field's value for the API; an empty one is null. */
export function toWholeNumber(text: string): number | null {
  const digits = toWesternDigits(text.trim());
  return digits === '' ? null : Number(digits);
}
