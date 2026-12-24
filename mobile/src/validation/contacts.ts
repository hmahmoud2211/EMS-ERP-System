import type { TFunction } from 'i18next';
import { z } from 'zod';

import { emailField, optionalText, orNull, phoneField, requiredText } from './fields';

/** Somebody to talk to at a customer or a supplier, as the API sends them. */
export interface Contact {
  id: string;
  name: string;
  job_title: string | null;
  mobile: string | null;
  phone: string | null;
  email: string | null;
  is_primary: boolean;
  active: boolean;
}

/** What the API takes for a contact of a customer or a supplier. */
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

export const EMPTY_CONTACT: ContactValues = {
  name: '',
  job_title: '',
  mobile: '',
  phone: '',
  email: '',
  is_primary: false,
  active: true,
};
export const CONTACT_FIELDS = Object.keys(EMPTY_CONTACT) as (keyof ContactValues)[];

export const toContactValues = (contact: Contact): ContactValues => ({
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
