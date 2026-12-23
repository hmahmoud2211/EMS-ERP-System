import type { TFunction } from 'i18next';
import { z } from 'zod';

import { normalDecimal } from '@/components';
import { isZeroDecimal } from '@/utils/decimals';
import { isDecimal, isPercent, isPositiveDecimal } from '@/validation/decimals';
import { optionalText, requiredText, toWholeNumber, wholeNumber } from '@/validation/fields';

import type { ContractStep } from '../constants/contractLooks';

// The API's limits (`app.modules.contracts.schemas`), so most mistakes show before sending.
const AMOUNT = { whole: 15, decimals: 4 } as const;
const TITLE_MAX = 200;
const TERMS_MAX = 4000;
const NOTE_MAX = 1000;
const ISSUER_MAX = 200;
const REFERENCE_MAX = 100;
const DESCRIPTION_MAX = 4000;
const GUARANTEE_KINDS = [
  'advance_payment',
  'performance',
  'retention',
  'warranty',
  'other',
] as const;

const isAmount = (text: string) => isDecimal(text, AMOUNT);
const isPositive = (text: string) => isPositiveDecimal(text, AMOUNT);
/** An amount that may take off: a minus sign, then an amount. */
const isChange = (text: string) => isAmount(normalDecimal(text).replace(/^-/, ''));

/** A day the user picked, or none. */
const day = z.string().nullable();

function required(context: z.RefinementCtx, t: TFunction, path: string) {
  context.addIssue({ code: 'custom', path: [path], message: t('validation.required') });
}

/** It ends on or after the day it starts. */
function inOrder(
  values: { starts_on: string | null; ends_on: string | null },
  context: z.RefinementCtx,
  t: TFunction,
) {
  if (values.starts_on && values.ends_on && values.ends_on < values.starts_on) {
    context.addIssue({
      code: 'custom',
      path: ['ends_on'],
      message: t('contracts.validation.endsBeforeStart'),
    });
  }
}

/** `CustomerContractCreate`: made from an accepted quotation or a won tender, one of the two. */
export function createConvertSchema(t: TFunction) {
  return z
    .object({
      source: z.enum(['quotation', 'tender']),
      quotation_id: z.string().nullable(),
      tender_id: z.string().nullable(),
      title: optionalText(t, TITLE_MAX),
      owner_user_id: z.string().nullable(),
      starts_on: day,
      ends_on: day,
    })
    .superRefine((values, context) => {
      if (values.source === 'quotation' && values.quotation_id === null) {
        required(context, t, 'quotation_id');
      }
      if (values.source === 'tender' && values.tender_id === null) {
        required(context, t, 'tender_id');
      }
      inOrder(values, context, t);
    });
}
export type ConvertValues = z.infer<ReturnType<typeof createConvertSchema>>;

/** `CustomerContractUpdate`: its terms while it is a draft or returned. */
export function createContractSchema(t: TFunction) {
  return z
    .object({
      title: requiredText(t, TITLE_MAX),
      owner_user_id: z.string().nullable(),
      value: z.string().refine(isAmount, t('contracts.validation.amount')),
      starts_on: day,
      ends_on: day,
      advance_percent: z.string().refine(isPercent, t('contracts.validation.percent')),
      retention_percent: z.string().refine(isPercent, t('contracts.validation.percent')),
      warranty_months: wholeNumber(t, 0, 120),
      warranty_remind_days_before: wholeNumber(t, 0, 90, { optional: true }),
      payment_terms: optionalText(t, TERMS_MAX),
    })
    .superRefine((values, context) => inOrder(values, context, t));
}
export type ContractValues = z.infer<ReturnType<typeof createContractSchema>>;

/** The day a contract was signed, completed, or terminated, and why it was terminated. */
export function createStepSchema(t: TFunction, step: ContractStep) {
  return z.object({ day, reason: optionalText(t, NOTE_MAX) }).superRefine((values, context) => {
    if (values.day === null) required(context, t, 'day');
    if (step === 'terminate' && values.reason.trim() === '') required(context, t, 'reason');
  });
}
export type StepValues = z.infer<ReturnType<typeof createStepSchema>>;

/** `MilestoneCreate` and `MilestoneUpdate`: no day, and it is billed on an event. */
export function createMilestoneSchema(t: TFunction) {
  return z.object({
    title: requiredText(t, TITLE_MAX),
    amount: z.string().refine(isPositive, t('contracts.validation.positive')),
    due_on: day,
  });
}
export type MilestoneValues = z.infer<ReturnType<typeof createMilestoneSchema>>;

/** `GuaranteeCreate` and `GuaranteeUpdate`: a reminder needs the day it expires. */
export function createGuaranteeSchema(t: TFunction) {
  return z
    .object({
      kind: z.enum(GUARANTEE_KINDS),
      issuer: requiredText(t, ISSUER_MAX),
      reference: optionalText(t, REFERENCE_MAX),
      amount: z.string().refine(isPositive, t('contracts.validation.positive')),
      currency_code: z.string().min(1, t('validation.required')),
      issued_on: day,
      expires_on: day,
      remind_days_before: wholeNumber(t, 0, 90, { optional: true }),
      note: optionalText(t, NOTE_MAX),
    })
    .superRefine((values, context) => {
      if (values.remind_days_before.trim() !== '' && values.expires_on === null) {
        context.addIssue({
          code: 'custom',
          path: ['expires_on'],
          message: t('contracts.validation.expiryForReminder'),
        });
      }
    });
}
export type GuaranteeValues = z.infer<ReturnType<typeof createGuaranteeSchema>>;

/** `VariationCreate` and `VariationUpdate`: it changes the value, the end, or both. */
export function createVariationSchema(t: TFunction) {
  return z
    .object({
      title: requiredText(t, TITLE_MAX),
      description: optionalText(t, DESCRIPTION_MAX),
      amount: z.string().refine(isChange, t('contracts.validation.change')),
      extension_days: wholeNumber(t, 0, 3650),
      cost_estimate: z
        .string()
        .refine((text) => text.trim() === '' || isAmount(text), t('contracts.validation.amount')),
      bill_on: day,
    })
    .superRefine((values, context) => {
      const still = isChange(values.amount) && isZeroDecimal(normalDecimal(values.amount));
      if (still && toWholeNumber(values.extension_days) === 0) {
        context.addIssue({
          code: 'custom',
          path: ['amount'],
          message: t('contracts.validation.noChange'),
        });
      }
    });
}
export type VariationValues = z.infer<ReturnType<typeof createVariationSchema>>;

/** The customer's answer to a variation: the day, and what they said. */
export function createAnswerSchema(t: TFunction) {
  return z
    .object({ answered_on: day, note: optionalText(t, NOTE_MAX) })
    .superRefine((values, context) => {
      if (values.answered_on === null) required(context, t, 'answered_on');
    });
}
export type AnswerValues = z.infer<ReturnType<typeof createAnswerSchema>>;
