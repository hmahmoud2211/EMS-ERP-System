import { plainNumber } from '@/utils/plainNumber';
import type { BankDetailsValues } from '@/validation/bankDetails';
import { orNull } from '@/validation/fields';

import type {
  BankAccountRead,
  EmergencyContactCreate,
  EmergencyContactRead,
  PersonalDetailsInput,
  PersonalDetailsRead,
} from '../api/profileApi';
import type {
  ContactDetailsValues,
  EmergencyContactValues,
  PersonalDetailsValues,
} from '../schemas/personalSchemas';

export function toContactDetailsValues(details: PersonalDetailsRead): ContactDetailsValues {
  return {
    personal_email: details.personal_email ?? '',
    personal_phone: details.personal_phone ?? '',
    home_address: details.home_address ?? '',
  };
}

export function toContactDetailsBody(values: ContactDetailsValues) {
  return {
    personal_email: orNull(values.personal_email),
    personal_phone: orNull(values.personal_phone),
    home_address: orNull(values.home_address),
  };
}

export const EMPTY_CONTACT_DETAILS: ContactDetailsValues = {
  personal_email: '',
  personal_phone: '',
  home_address: '',
};

export const EMPTY_PERSONAL_DETAILS: PersonalDetailsValues = {
  ...EMPTY_CONTACT_DETAILS,
  national_id: '',
  remove_national_id: false,
  date_of_birth: null,
  gender: '',
  marital_status: '',
  nationality_code: '',
};

export function toPersonalDetailsValues(details: PersonalDetailsRead): PersonalDetailsValues {
  return {
    ...toContactDetailsValues(details),
    national_id: '',
    remove_national_id: false,
    date_of_birth: details.date_of_birth,
    gender: details.gender ?? '',
    marital_status: details.marital_status ?? '',
    nationality_code: details.nationality_code ?? '',
  };
}

/** Without the national ID when it is neither replaced nor removed, so that it stays. */
export function toPersonalDetailsBody(values: PersonalDetailsValues): PersonalDetailsInput {
  const typed = plainNumber(values.national_id);
  const nationalId = values.remove_national_id ? null : typed || undefined;
  return {
    ...toContactDetailsBody(values),
    ...(nationalId === undefined ? {} : { national_id: nationalId }),
    date_of_birth: values.date_of_birth,
    gender: values.gender || null,
    marital_status: values.marital_status || null,
    nationality_code: orNull(values.nationality_code),
  };
}

export const EMPTY_EMERGENCY_CONTACT: EmergencyContactValues = {
  name: '',
  relationship: null,
  phone: '',
  other_phone: '',
};

export function toEmergencyContactValues(contact: EmergencyContactRead): EmergencyContactValues {
  const { name, relationship, phone, other_phone } = contact;
  return { name, relationship, phone, other_phone: other_phone ?? '' };
}

export function toEmergencyContactBody(values: EmergencyContactValues): EmergencyContactCreate {
  return {
    ...values,
    relationship: values.relationship ?? 'other', // The schema has checked it.
    other_phone: orNull(values.other_phone),
  };
}

export function toBankAccountValues(account: BankAccountRead): BankDetailsValues {
  return {
    is_new: false,
    bank_name: account.bank_name,
    holder_name: account.holder_name,
    number_type: account.number_type,
    number: '',
    swift_code: account.swift_code ?? '',
    currency_code: account.currency_code ?? '',
  };
}
