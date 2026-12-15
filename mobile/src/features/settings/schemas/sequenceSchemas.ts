import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredText, toWholeNumber, wholeNumber } from '@/validation/fields';

import type { NextNumber, SequenceRead, SequenceUpdate } from '../api/sequencesApi';

const MAX_PADDING = 12;
const MAX_NUMBER = 999_999_999_999;
const SERIES = /^[A-Za-z0-9][A-Za-z0-9._-]*$/;

/** `DocumentSequenceUpdate`; the API checks that the prefix names what the numbers restart by. */
export function createSequenceFormatSchema(t: TFunction) {
  return z.object({
    prefix: z
      .string()
      .trim()
      .max(30, t('validation.tooLong', { max: 30 })),
    padding: wholeNumber(t, 1, MAX_PADDING),
    reset_policy: z.enum(['never', 'yearly', 'fiscal_year']),
  });
}

export type SequenceFormatValues = z.infer<ReturnType<typeof createSequenceFormatSchema>>;

export const EMPTY_FORMAT: SequenceFormatValues = {
  prefix: '',
  padding: '',
  reset_policy: 'never',
};

export const toFormatValues = (sequence: SequenceRead): SequenceFormatValues => ({
  prefix: sequence.prefix,
  padding: String(sequence.padding),
  reset_policy: sequence.reset_policy,
});

export const toFormatBody = ({ padding, ...values }: SequenceFormatValues): SequenceUpdate => ({
  ...values,
  padding: toWholeNumber(padding) ?? 1,
});

/** `NextNumber`: a kind numbered by series, such as journal entries, names the series too. */
export const createNextNumberSchema = (bySeries: boolean) => (t: TFunction) =>
  z.object({
    series: bySeries ? requiredText(t, 20).regex(SERIES, t('validation.code')) : z.string(),
    next_number: wholeNumber(t, 1, MAX_NUMBER),
  });

export type NextNumberValues = z.infer<ReturnType<ReturnType<typeof createNextNumberSchema>>>;

export const toNextNumberBody = (values: NextNumberValues): NextNumber => ({
  next_number: toWholeNumber(values.next_number) ?? 1,
  ...(values.series && { series: values.series }),
});
