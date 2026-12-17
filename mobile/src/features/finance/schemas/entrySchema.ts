import type { TFunction } from 'i18next';
import type { Path } from 'react-hook-form';
import { z } from 'zod';

import { isPositiveDecimal } from '@/validation/decimals';
import { optionalText, requiredText } from '@/validation/fields';

import { AMOUNT } from './decimalText';

const MAX_LINES = 200;
const MAX_DESCRIPTION = 500;
const MAX_LINE_DESCRIPTION = 300;

const chosen = (t: TFunction) =>
  z
    .string()
    .nullable()
    .refine((id): boolean => id !== null, t('validation.required'));

const lineSchema = (t: TFunction) =>
  z.object({
    account_id: chosen(t),
    /** Shown while the line is closed; the API needs only the id. */
    account_name: z.string(),
    side: z.enum(['debit', 'credit']),
    money: z.object({
      amount: z
        .string()
        .refine((text) => isPositiveDecimal(text, AMOUNT), t('finance.validation.amount')),
      currency: z.string().min(1, t('validation.required')),
    }),
    cost_center_id: z.string().nullable(),
    cost_center_name: z.string(),
    // Other modules' records, kept as they are: none can be chosen here yet.
    analytic_account_id: z.string().nullable(),
    finance_partner_id: z.string().nullable(),
    description: optionalText(t, MAX_LINE_DESCRIPTION),
  });

/** A draft entry. It may be out of balance: the API checks that when it is posted. */
export function createEntrySchema(t: TFunction) {
  return z.object({
    journal_id: chosen(t),
    entry_date: chosen(t),
    description: requiredText(t, MAX_DESCRIPTION),
    lines: z
      .array(lineSchema(t))
      .min(1, t('finance.entries.lines.none'))
      .max(MAX_LINES, t('validation.tooManyChoices', { max: MAX_LINES })),
  });
}
export type EntryValues = z.infer<ReturnType<typeof createEntrySchema>>;
export type LineValues = EntryValues['lines'][number];

const LINE_FIELDS = [
  'account_id',
  'money.amount',
  'money.currency',
  'cost_center_id',
  'description',
] as const;

/** The form's fields the API may name in its errors, once `entryField` has renamed them. */
export const ENTRY_API_NAMES: Path<EntryValues>[] = [
  'journal_id',
  'entry_date',
  'description',
  ...Array.from({ length: MAX_LINES }, (_, index) =>
    LINE_FIELDS.map((field) => `lines.${index}.${field}` as const),
  ).flat(),
];

/** The form's field for one the API names: a line has one amount with a side, not two. */
export function entryField(name: string): string {
  return name
    .replace(/^(lines\.\d+)\.(debit|credit)$/, '$1.money.amount')
    .replace(/^(lines\.\d+)\.currency_code$/, '$1.money.currency');
}
