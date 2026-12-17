import { orNull } from '@/validation/fields';

import type { ContactRead, CustomerRead } from '../api/crmApi';
import type { ContactValues, CustomerValues, RatingValues } from '../schemas/customerSchemas';

export const EMPTY_CUSTOMER: CustomerValues = {
  kind: 'company',
  name_en: '',
  name_ar: '',
  segment_id: null,
  owner_user_id: null,
  phone: '',
  email: '',
  website: '',
  address: '',
  city: '',
  country_code: '',
  tax_registration_no: '',
  commercial_registration_no: '',
  currency_code: '',
  notes: '',
};

export const toCustomerValues = (customer: CustomerRead): CustomerValues => ({
  kind: customer.kind,
  name_en: customer.name_en ?? '',
  name_ar: customer.name_ar ?? '',
  segment_id: customer.segment?.id ?? null,
  owner_user_id: customer.owner?.id ?? null,
  phone: customer.phone ?? '',
  email: customer.email ?? '',
  website: customer.website ?? '',
  address: customer.address ?? '',
  city: customer.city ?? '',
  country_code: customer.country_code ?? '',
  tax_registration_no: customer.tax_registration_no ?? '',
  commercial_registration_no: customer.commercial_registration_no ?? '',
  currency_code: customer.currency_code ?? '',
  notes: customer.notes ?? '',
});

export const toCustomerBody = (values: CustomerValues) => ({
  kind: values.kind,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
  segment_id: values.segment_id,
  phone: orNull(values.phone),
  email: orNull(values.email),
  website: orNull(values.website),
  address: orNull(values.address),
  city: orNull(values.city),
  country_code: orNull(values.country_code)?.toUpperCase() ?? null,
  tax_registration_no: orNull(values.tax_registration_no),
  commercial_registration_no: orNull(values.commercial_registration_no),
  currency_code: orNull(values.currency_code),
  notes: orNull(values.notes),
  ...inChargeOf(values),
});
export type CustomerBody = ReturnType<typeof toCustomerBody>;

/** Nobody chosen leaves it to the API: a new record is then its author's. */
export function inChargeOf({ owner_user_id: owner }: { owner_user_id: string | null }) {
  return owner === null ? {} : { owner_user_id: owner };
}

export const EMPTY_CONTACT: ContactValues = {
  name: '',
  job_title: '',
  mobile: '',
  phone: '',
  email: '',
  is_primary: false,
  active: true,
};

export const toContactValues = (contact: ContactRead): ContactValues => ({
  name: contact.name,
  job_title: contact.job_title ?? '',
  mobile: contact.mobile ?? '',
  phone: contact.phone ?? '',
  email: contact.email ?? '',
  is_primary: contact.is_primary,
  active: contact.active,
});

export const toContactBody = (values: ContactValues) => ({
  name: values.name,
  job_title: orNull(values.job_title),
  mobile: orNull(values.mobile),
  phone: orNull(values.phone),
  email: orNull(values.email),
  // Somebody who has left isn't the one to talk to.
  is_primary: values.is_primary && values.active,
  active: values.active,
});
export type ContactBody = ReturnType<typeof toContactBody>;

/** The form has checked that the score and the day are there. */
export const toRatingBody = (values: RatingValues) => ({
  score: Number(values.score),
  rated_on: values.rated_on ?? '',
  contact_id: orNull(values.contact_id),
  comment: orNull(values.comment),
});
