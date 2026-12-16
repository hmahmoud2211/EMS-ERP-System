import type { TFunction } from 'i18next';
import { z } from 'zod';

// International codes as the API takes them, in either case (`app.shared.schemas.fields`).
const COUNTRY = /^[A-Za-z]{2}$/;
const CURRENCY = /^[A-Za-z]{3}$/;

function codeOf(pattern: RegExp, required: boolean, message: string) {
  const text = z.string().trim();
  return required
    ? text.regex(pattern, message)
    : text.refine((value) => value === '' || pattern.test(value), message);
}

/** A two-letter country code (`CountryCode`), such as EG; `required: false` lets it stay empty. */
export function countryField(t: TFunction, { required = true } = {}) {
  return codeOf(COUNTRY, required, t('validation.country'));
}

/** A three-letter currency code (`CurrencyCode`), such as EGP; the same. */
export function currencyField(t: TFunction, { required = true } = {}) {
  return codeOf(CURRENCY, required, t('validation.currency'));
}
