import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredOneOf } from '@/validation/choices';
import { countryField } from '@/validation/codes';
import { emailField, optionalText, phoneField, requiredText } from '@/validation/fields';

import {
  GENDERS,
  MARITAL_STATUSES,
  MAX_EMERGENCY_CONTACTS,
  RELATIONSHIPS,
} from '../constants/choices';
import { plainNumber } from '@/utils/plainNumber';

const NATIONAL_ID = /^[A-Za-z0-9]{5,30}$/;

/** `ContactDetailsUpdate`: what an employee may change of their own details. */
export function createContactDetailsSchema(t: TFunction) {
  return z.object({
    personal_email: emailField(t, { required: false }),
    personal_phone: phoneField(t),
    home_address: optionalText(t, 300),
  });
}
export type ContactDetailsValues = z.infer<ReturnType<typeof createContactDetailsSchema>>;

/** `PersonalDetailsInput` and `PersonalDetailsUpdate`. A recorded national ID isn't in the form:
 * one typed replaces it, and `remove_national_id` takes it out. */
export function createPersonalDetailsSchema(t: TFunction) {
  return createContactDetailsSchema(t).extend({
    national_id: z
      .string()
      .refine(
        (value) => plainNumber(value) === '' || NATIONAL_ID.test(plainNumber(value)),
        t('employees.personal.nationalIdInvalid'),
      ),
    remove_national_id: z.boolean(),
    date_of_birth: z.string().nullable(),
    // `''`: not given.
    gender: z.enum(['', ...GENDERS]),
    marital_status: z.enum(['', ...MARITAL_STATUSES]),
    nationality_code: countryField(t, { required: false }),
  });
}
export type PersonalDetailsValues = z.infer<ReturnType<typeof createPersonalDetailsSchema>>;

/** `EmergencyContactCreate` and `EmergencyContactUpdate`. */
export function createEmergencyContactSchema(t: TFunction) {
  return z.object({
    name: requiredText(t, 200),
    relationship: requiredOneOf(t, RELATIONSHIPS),
    phone: phoneField(t, { required: true }),
    other_phone: phoneField(t),
  });
}
export type EmergencyContactValues = z.infer<ReturnType<typeof createEmergencyContactSchema>>;

/** The emergency contacts of somebody new, under the name the API knows them by. */
export function createEmergencyContactsSchema(t: TFunction) {
  return z.object({
    emergency_contacts: z.array(createEmergencyContactSchema(t)).max(MAX_EMERGENCY_CONTACTS),
  });
}
export type EmergencyContactsValues = z.infer<ReturnType<typeof createEmergencyContactsSchema>>;
