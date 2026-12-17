import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredChoice, requiredOneOf, requireOrder } from '@/validation/choices';
import {
  codeField,
  optionalText,
  requireOneName,
  toWholeNumber,
  wholeNumber,
} from '@/validation/fields';

import { isDays, MAX_DAYS } from './leaveSchemas';

export const ACCRUALS = ['yearly', 'monthly'] as const;
/** The API's limits (D-107): steps of a policy, months of service, and days asked for late. */
export const MAX_STEPS = 10;
const MAX_MONTHS = 600;
const MAX_BACKDATED = 365;
const MAX_CARRIED_MONTHS = 11;

/** `LeaveTypeCreate`; of these, an edited type keeps how it counts. */
export function createTypeSchema(t: TFunction) {
  return z
    .object({
      code: codeField(t),
      name_en: optionalText(t, 200),
      name_ar: optionalText(t, 200),
      is_paid: z.boolean(),
      has_balance: z.boolean(),
      also_deducts_from_id: z.string().nullable(),
      day_count: z.enum(['working_days', 'calendar_days']),
      allows_half_days: z.boolean(),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type TypeValues = z.infer<ReturnType<typeof createTypeSchema>>;

/** A number of days; empty where there is no such limit. */
function daysField(t: TFunction, { optional = false, zero = false } = {}) {
  return z
    .string()
    .refine(
      (text) => (text.trim() === '' ? optional : isDays(text, { zero })),
      t(zero ? 'leave.validation.daysOrNone' : 'leave.validation.days', { max: MAX_DAYS }),
    );
}

/** What a policy of a type with a balance gives, and what becomes of the days that are left. */
const accrualFields = (t: TFunction) =>
  z.object({
    accrual: requiredOneOf(t, ACCRUALS),
    steps: z
      .array(
        z.object({
          after_months: wholeNumber(t, 0, MAX_MONTHS),
          days: daysField(t, { zero: true }),
        }),
      )
      .min(1)
      .max(MAX_STEPS),
    carryover_max_days: daysField(t, { optional: true, zero: true }),
    carryover_expires_after_months: wholeNumber(t, 1, MAX_CARRIED_MONTHS, { optional: true }),
  });

/** Checks those only for such a type: one without a balance doesn't show them, whatever was typed
 * for a type chosen before. */
function checkAccrual(t: TFunction) {
  const fields = accrualFields(t);
  return (values: PolicyValues, context: z.RefinementCtx) => {
    if (!values.has_balance) return;
    for (const { path, message } of fields.safeParse(values).error?.issues ?? []) {
      context.addIssue({ code: 'custom', path, message });
    }
    values.steps.forEach(({ after_months: after }, index) => {
      const before = values.steps[index - 1];
      if (before && (toWholeNumber(after) ?? 0) <= (toWholeNumber(before.after_months) ?? 0)) {
        const path = ['steps', index, 'after_months'];
        context.addIssue({ code: 'custom', path, message: t('leave.validation.stepOrder') });
      }
    });
  };
}

const policyFields = (t: TFunction) =>
  z.object({
    leave_type_id: requiredChoice(t),
    /** Of the chosen type; the API goes by the type itself. */
    has_balance: z.boolean(),
    branch_id: z.string().nullable(),
    starts_on: requiredChoice(t),
    ends_on: z.string().nullable(),
    accrual: z.enum(ACCRUALS).nullable(),
    /** The first is from the first day of service, and stays so. */
    steps: z.array(z.object({ after_months: z.string(), days: z.string() })),
    carryover_max_days: z.string(),
    carryover_expires_after_months: z.string(),
    notice_days: wholeNumber(t, 0, MAX_DAYS, { optional: true }),
    backdated_days: wholeNumber(t, 0, MAX_BACKDATED, { optional: true }),
    max_days_per_request: daysField(t, { optional: true }),
    available_after_months: wholeNumber(t, 0, MAX_MONTHS, { optional: true }),
    document_after_days: wholeNumber(t, 0, MAX_DAYS, { optional: true }),
  });
export type PolicyValues = z.infer<ReturnType<typeof policyFields>>;

/** `LeavePolicyCreate` and `LeavePolicyUpdate`. */
export function createPolicySchema(t: TFunction) {
  return policyFields(t)
    .superRefine(requireOrder(t, 'starts_on', ['ends_on']))
    .superRefine(checkAccrual(t))
    .superRefine((values, context) => {
      if (toWholeNumber(values.notice_days) && toWholeNumber(values.backdated_days)) {
        const message = t('leave.validation.noticeOrBackdated');
        context.addIssue({ code: 'custom', path: ['backdated_days'], message });
      }
    });
}

export function createLeaveSettingsSchema() {
  /** 1 to 12, as the select's text. */
  return z.object({ year_start_month: z.string() });
}
export type LeaveSettingsValues = z.infer<ReturnType<typeof createLeaveSettingsSchema>>;
