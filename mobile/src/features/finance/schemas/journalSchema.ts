import type { TFunction } from 'i18next';
import { z } from 'zod';

import { codeField, optionalText, orNull, requireOneName } from '@/validation/fields';

import type { JournalRead } from '../api/structuresApi';

/** In the order a ledger's set-up usually lists them. */
export const JOURNAL_TYPES = [
  'general',
  'sales',
  'purchase',
  'cash',
  'bank',
  'payroll',
  'inventory',
  'depreciation',
] as const satisfies readonly JournalRead['journal_type'][];

/** `JournalCreate` and `JournalUpdate`. */
export function createJournalSchema(t: TFunction) {
  return z
    .object({
      code: codeField(t),
      name_en: optionalText(t, 200),
      name_ar: optionalText(t, 200),
      journal_type: z.enum(JOURNAL_TYPES),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'));
}
export type JournalValues = z.infer<ReturnType<typeof createJournalSchema>>;

export const EMPTY_JOURNAL: JournalValues = {
  code: '',
  name_en: '',
  name_ar: '',
  journal_type: 'general',
};

export const toJournalValues = (journal: JournalRead): JournalValues => ({
  code: journal.code,
  name_en: journal.name_en ?? '',
  name_ar: journal.name_ar ?? '',
  journal_type: journal.journal_type,
});

export const toJournalBody = (values: JournalValues) => ({
  ...values,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
});
