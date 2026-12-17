import { normalDecimal } from '@/components';
import { plainDecimal } from '@/utils/decimals';
import { orNull, toWholeNumber } from '@/validation/fields';

import type { LeavePolicy, LeaveType } from '../api/setUpApi';
import type { PolicyValues, TypeValues } from '../schemas/setUpSchemas';

/** A type counts working days and has a balance, unless it is said otherwise: as the API has it. */
export const EMPTY_TYPE: TypeValues = {
  code: '',
  name_en: '',
  name_ar: '',
  is_paid: true,
  has_balance: true,
  also_deducts_from_id: null,
  day_count: 'working_days',
  allows_half_days: false,
};

export const toTypeValues = (type: LeaveType): TypeValues => ({
  code: type.code,
  name_en: type.name_en ?? '',
  name_ar: type.name_ar ?? '',
  is_paid: type.is_paid,
  has_balance: type.has_balance,
  also_deducts_from_id: type.also_deducts_from_id,
  day_count: type.day_count,
  allows_half_days: type.allows_half_days,
});

export const toTypeBody = (values: TypeValues) => ({
  ...values,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
});

/** The app suggests no number: how many days, and every limit, is the organization's to say. */
export const EMPTY_POLICY: PolicyValues = {
  leave_type_id: null,
  has_balance: false,
  branch_id: null,
  starts_on: null,
  ends_on: null,
  accrual: null,
  steps: [{ after_months: '0', days: '' }],
  carryover_max_days: '',
  carryover_expires_after_months: '',
  notice_days: '',
  backdated_days: '',
  max_days_per_request: '',
  available_after_months: '',
  document_after_days: '',
};

const typed = (number: number | null) => (number === null ? '' : String(number));
const typedLimit = (number: number) => (number === 0 ? '' : String(number));
const typedDays = (days: string | null) => (days === null ? '' : plainDecimal(days));

export const toPolicyValues = (policy: LeavePolicy): PolicyValues => ({
  leave_type_id: policy.leave_type.id,
  has_balance: policy.accrual !== null,
  branch_id: policy.branch?.id ?? null,
  starts_on: policy.starts_on,
  ends_on: policy.ends_on,
  accrual: policy.accrual,
  steps: policy.accrual
    ? policy.steps.map((step) => ({
        after_months: String(step.after_months),
        days: plainDecimal(step.days),
      }))
    : EMPTY_POLICY.steps,
  carryover_max_days: typedDays(policy.carryover_max_days),
  carryover_expires_after_months: typed(policy.carryover_expires_after_months),
  notice_days: typedLimit(policy.notice_days),
  backdated_days: typedLimit(policy.backdated_days),
  max_days_per_request: typedDays(policy.max_days_per_request),
  available_after_months: typedLimit(policy.available_after_months),
  document_after_days: typed(policy.document_after_days),
});

const daysOrNull = (text: string) => {
  const days = orNull(text);
  return days === null ? null : normalDecimal(days);
};

const NO_ACCRUAL = {
  accrual: null,
  steps: [],
  carryover_max_days: null,
  carryover_expires_after_months: null,
};

function accrualOf(values: PolicyValues) {
  if (!values.has_balance) return NO_ACCRUAL;
  return {
    accrual: values.accrual,
    steps: values.steps.map((step) => ({
      after_months: toWholeNumber(step.after_months) ?? 0,
      days: normalDecimal(step.days),
    })),
    carryover_max_days: daysOrNull(values.carryover_max_days),
    carryover_expires_after_months: toWholeNumber(values.carryover_expires_after_months),
  };
}

export const toPolicyBody = (values: PolicyValues) => ({
  leave_type_id: values.leave_type_id ?? '',
  branch_id: values.branch_id,
  // The schema has checked that it is there.
  starts_on: values.starts_on ?? '',
  ends_on: values.ends_on,
  ...accrualOf(values),
  notice_days: toWholeNumber(values.notice_days) ?? 0,
  backdated_days: toWholeNumber(values.backdated_days) ?? 0,
  max_days_per_request: daysOrNull(values.max_days_per_request),
  available_after_months: toWholeNumber(values.available_after_months) ?? 0,
  document_after_days: toWholeNumber(values.document_after_days),
});
export type PolicyBody = ReturnType<typeof toPolicyBody>;
