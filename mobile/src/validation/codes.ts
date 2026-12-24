import type { TFunction } from 'i18next';
import { z } from 'zod';

// International codes as the API takes them, in either case (`app.shared.schemas.fields`).
const COUNTRY = /^[A-Za-z]{2}$/;
const CURRENCY = /^[A-Za-z]{3}$/;
const WEBSITE = /^(https?:\/\/)?[^\s/@]+\.[^\s@]+$/;
// Printable ASCII, which is what barcodes hold. Upper and lower case are two codes.
const BARCODE = /^[\x20-\x7E]{1,200}$/;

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

/** A web address, with or without `https://`. It may stay empty. */
export function websiteField(t: TFunction) {
  return z
    .string()
    .trim()
    .max(200, t('validation.tooLong', { max: 200 }))
    .refine((value) => value === '' || WEBSITE.test(value), t('validation.website'));
}

/** Whether what a scanner read, or somebody typed, can be a product's barcode (D-161). */
export const isBarcode = (code: string) => BARCODE.test(code);

/** A product's barcode; `required: false` lets it stay empty. */
export function barcodeField(t: TFunction, { required = true } = {}) {
  const text = z.string().trim();
  return (required ? text.min(1, t('validation.required')) : text).refine(
    (value) => value === '' || isBarcode(value),
    t('validation.barcode'),
  );
}
