import type { TFunction } from 'i18next';
import { z } from 'zod';

import { isDecimal } from '@/validation/decimals';
import { optionalText, requiredText } from '@/validation/fields';

import type { Outcome } from '../constants/tenderLooks';

// The API's limits (`app.modules.tenders.schemas`), so most mistakes show before sending.
const AMOUNT = { whole: 15, decimals: 4 } as const;
const isAmount = (text: string) => isDecimal(text, AMOUNT);
const KINDS = ['rfq', 'rfp', 'public_tender', 'private_tender'] as const;
const DEADLINE_KINDS = [
  'site_visit',
  'clarifications',
  'submission',
  'bid_opening',
  'other',
] as const;

/** A day and a time on the user's clock, each a field of its own, both needed. */
const wallTime = { date: z.string().nullable(), time: z.string().nullable() };

function requireWallTime(
  values: { date: string | null; time: string | null },
  context: z.RefinementCtx,
  t: TFunction,
) {
  for (const path of ['date', 'time'] as const) {
    if (values[path] === null) {
      context.addIssue({ code: 'custom', path: [path], message: t('validation.required') });
    }
  }
}

/** `TenderCreate` and `TenderUpdate`, the submission deadline as a day and a time. */
export function createTenderSchema(t: TFunction) {
  return z
    .object({
      kind: z.enum(KINDS),
      title: requiredText(t, 200),
      customer_id: z.string().nullable(),
      opportunity_id: z.string().nullable(),
      reference: optionalText(t, 100),
      currency_code: z.string().min(1, t('validation.required')),
      estimated_value: z
        .string()
        .refine((text) => text.trim() === '' || isAmount(text), t('tenders.validation.amount')),
      ...wallTime,
      /** Minutes before, or empty for no reminder. */
      reminder: z.string(),
      needs_technical_offer: z.boolean(),
      needs_commercial_offer: z.boolean(),
      owner_user_id: z.string().nullable(),
      description: optionalText(t, 4000),
    })
    .superRefine((values, context) => {
      if (values.customer_id === null) {
        context.addIssue({
          code: 'custom',
          path: ['customer_id'],
          message: t('validation.required'),
        });
      }
      if (!values.needs_technical_offer && !values.needs_commercial_offer) {
        context.addIssue({
          code: 'custom',
          path: ['needs_commercial_offer'],
          message: t('tenders.validation.anOffer'),
        });
      }
      requireWallTime(values, context, t);
    });
}
export type TenderValues = z.infer<ReturnType<typeof createTenderSchema>>;

/** `DeadlineCreate` and `DeadlineUpdate`: an `other` one is named. */
export function createDeadlineSchema(t: TFunction) {
  return z
    .object({
      kind: z.enum(DEADLINE_KINDS),
      title: optionalText(t, 200),
      ...wallTime,
      reminder: z.string(),
    })
    .superRefine((values, context) => {
      if (values.kind === 'other' && values.title.trim() === '') {
        context.addIssue({ code: 'custom', path: ['title'], message: t('validation.required') });
      }
      requireWallTime(values, context, t);
    });
}
export type DeadlineValues = z.infer<ReturnType<typeof createDeadlineSchema>>;

/** What became of a tender: the value it was won for, or why it wasn't bid for. */
export function createOutcomeSchema(t: TFunction, outcome: Outcome) {
  return z
    .object({
      outcome_on: z.string().nullable(),
      awarded_value: z.string(),
      note: optionalText(t, 1000),
    })
    .superRefine((values, context) => {
      const wrong = (path: string, message: string) =>
        context.addIssue({ code: 'custom', path: [path], message });
      if (values.outcome_on === null) wrong('outcome_on', t('validation.required'));
      if (outcome === 'award' && !isAmount(values.awarded_value)) {
        wrong('awarded_value', t('tenders.validation.amount'));
      }
      if (outcome === 'decline' && values.note.trim() === '') {
        wrong('note', t('validation.required'));
      }
    });
}
export type OutcomeValues = z.infer<ReturnType<typeof createOutcomeSchema>>;

/** The quotation to the issuer, and which of the tender's documents is the technical offer. */
export const offersSchema = z.object({
  quotation_id: z.string().nullable(),
  /** Empty for none. */
  technical_link_id: z.string(),
});
export type OffersValues = z.infer<typeof offersSchema>;
