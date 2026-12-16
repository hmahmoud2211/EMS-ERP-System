import { orNull, toWholeNumber } from '@/validation/fields';
import { uploadedIds } from '@/utils/uploads';

import type { ContractCreate, ContractRead, OnboardingCreate } from '../api/profileApi';
import type { ContractValues } from '../schemas/contractSchemas';
import { storedPapers } from './papers';

/** HR hears about an end this many days before, as the API has it, unless they say otherwise. */
export const DEFAULT_REMINDER = '30';

export const EMPTY_CONTRACT: ContractValues = {
  employment_type_id: null,
  reference: '',
  starts_on: null,
  ends_on: null,
  ended_on: null,
  probation_ends_on: null,
  notice_days: '',
  remind_days_before: DEFAULT_REMINDER,
  file_ids: [],
};

export function toContractValues(contract: ContractRead): ContractValues {
  return {
    employment_type_id: contract.employment_type.id,
    reference: contract.reference ?? '',
    starts_on: contract.starts_on,
    ends_on: contract.ends_on,
    ended_on: contract.ended_on,
    probation_ends_on: contract.probation_ends_on,
    notice_days: contract.notice_days?.toString() ?? '',
    remind_days_before: contract.remind_days_before.toString(),
    file_ids: storedPapers(contract.files),
  };
}

/** A new employee's first contract: one that ended already would not be it. */
export function toFirstContract(values: ContractValues): OnboardingCreate['contract'] {
  return {
    employment_type_id: values.employment_type_id ?? '', // The schema has checked it.
    reference: orNull(values.reference),
    starts_on: values.starts_on,
    ends_on: values.ends_on,
    probation_ends_on: values.probation_ends_on,
    notice_days: toWholeNumber(values.notice_days),
    remind_days_before: toWholeNumber(values.remind_days_before) ?? 0,
    file_ids: uploadedIds(values.file_ids),
  };
}

export function toContractBody(values: ContractValues): ContractCreate {
  return {
    ...toFirstContract(values),
    starts_on: values.starts_on ?? '', // The schema has checked it.
    ended_on: values.ended_on,
  };
}
