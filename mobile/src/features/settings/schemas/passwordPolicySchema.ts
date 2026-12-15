import type { TFunction } from 'i18next';
import type { Path } from 'react-hook-form';
import { z } from 'zod';

import { toWesternDigits } from '@/localization';

import type { PasswordPolicyRead, PasswordPolicyUpdate } from '../api/settingsApi';

/**
 * The ranges the API accepts (SECURITY §3.1, `account_policy`). They are checked here only to
 * say so sooner; the API checks them again.
 */
export const POLICY_RANGES = {
  min_length: [10, 128],
  history_count: [1, 24],
  max_age_days: [30, 730],
  lockout_threshold: [3, 10],
  lockout_minutes: [15, 1440],
} as const;

type NumberField = keyof typeof POLICY_RANGES;

/** The form's values: numbers as typed, and an empty expiry for "never". */
export type PasswordPolicyValues = { [Field in NumberField]: string } & {
  require_upper: boolean;
  require_lower: boolean;
  require_digit: boolean;
  require_symbol: boolean;
  mfa_required: boolean;
};

export const POLICY_FIELDS: readonly Path<PasswordPolicyValues>[] = [
  'min_length',
  'require_upper',
  'require_lower',
  'require_digit',
  'require_symbol',
  'history_count',
  'max_age_days',
  'lockout_threshold',
  'lockout_minutes',
  'mfa_required',
];

const WHOLE = /^\d+$/;

function toNumber(text: string): number {
  return Number(toWesternDigits(text.trim()));
}

function whole(t: TFunction, field: NumberField, optional = false) {
  const [min, max] = POLICY_RANGES[field];
  return z.string().refine(
    (text) => {
      const digits = toWesternDigits(text.trim());
      if (digits === '') return optional;
      return WHOLE.test(digits) && Number(digits) >= min && Number(digits) <= max;
    },
    t('settings.policy.range', { min, max }),
  );
}

export function passwordPolicySchema(
  t: TFunction,
): z.ZodType<PasswordPolicyValues, PasswordPolicyValues> {
  return z.object({
    min_length: whole(t, 'min_length'),
    require_upper: z.boolean(),
    require_lower: z.boolean(),
    require_digit: z.boolean(),
    require_symbol: z.boolean(),
    history_count: whole(t, 'history_count'),
    max_age_days: whole(t, 'max_age_days', true),
    lockout_threshold: whole(t, 'lockout_threshold'),
    lockout_minutes: whole(t, 'lockout_minutes'),
    mfa_required: z.boolean(),
  });
}

export const EMPTY_POLICY: PasswordPolicyValues = {
  min_length: '',
  require_upper: false,
  require_lower: false,
  require_digit: false,
  require_symbol: false,
  history_count: '',
  max_age_days: '',
  lockout_threshold: '',
  lockout_minutes: '',
  mfa_required: false,
};

export function toPolicyValues(policy: PasswordPolicyRead): PasswordPolicyValues {
  return {
    ...policy,
    min_length: String(policy.min_length),
    history_count: String(policy.history_count),
    max_age_days: policy.max_age_days === null ? '' : String(policy.max_age_days),
    lockout_threshold: String(policy.lockout_threshold),
    lockout_minutes: String(policy.lockout_minutes),
  };
}

export function toPolicyBody(values: PasswordPolicyValues): PasswordPolicyUpdate {
  return {
    min_length: toNumber(values.min_length),
    require_upper: values.require_upper,
    require_lower: values.require_lower,
    require_digit: values.require_digit,
    require_symbol: values.require_symbol,
    history_count: toNumber(values.history_count),
    max_age_days: values.max_age_days.trim() === '' ? null : toNumber(values.max_age_days),
    lockout_threshold: toNumber(values.lockout_threshold),
    lockout_minutes: toNumber(values.lockout_minutes),
    mfa_required: values.mfa_required,
  };
}
