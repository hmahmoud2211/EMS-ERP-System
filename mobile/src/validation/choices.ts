import type { TFunction } from 'i18next';
import { z } from 'zod';

/** A choice or a day the form can't be sent without; not a type guard, so values and output
 * match. */
export function requiredChoice(t: TFunction) {
  return z
    .string()
    .nullable()
    .refine((value) => Boolean(value), t('validation.required'));
}

/** The same for a choice among fixed options. */
export function requiredOneOf<const Options extends readonly [string, ...string[]]>(
  t: TFunction,
  options: Options,
) {
  return z
    .enum(options)
    .nullable()
    .refine((value) => Boolean(value), t('validation.required'));
}

type DayField<Values> = keyof Values & string;

/**
 * Days in order (`YYYY-MM-DD`): each of `later` is on or after `earlier`, when both are given.
 * The error stands on the later one.
 */
export function requireOrder<Values extends Record<string, unknown>>(
  t: TFunction,
  earlier: DayField<Values>,
  later: readonly DayField<Values>[],
) {
  return (values: Values, context: z.RefinementCtx) => {
    const start = values[earlier];
    if (typeof start !== 'string' || start === '') return;
    for (const field of later) {
      const end = values[field];
      if (typeof end === 'string' && end !== '' && end < start) {
        context.addIssue({ code: 'custom', path: [field], message: t('validation.dateOrder') });
      }
    }
  };
}
