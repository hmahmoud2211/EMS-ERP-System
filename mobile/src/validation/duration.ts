import type { TFunction } from 'i18next';
import type { z } from 'zod';

import { toWholeNumber, wholeNumber } from './fields';

const HOUR = 60;
export const MINUTES_IN_A_DAY = 24 * HOUR;

/** A length of time typed as hours and minutes (`FormDuration`). */
export interface DurationValues {
  hours: string;
  minutes: string;
}

/** The two fields of a form's schema; `requireDuration` checks them together. */
export const durationFields = (t: TFunction) => ({
  hours: wholeNumber(t, 0, 24, { optional: true }),
  minutes: wholeNumber(t, 0, HOUR - 1, { optional: true }),
});

/** What was typed, in minutes. */
export function durationMinutes({ hours, minutes }: DurationValues): number {
  return (toWholeNumber(hours) ?? 0) * HOUR + (toWholeNumber(minutes) ?? 0);
}

/** Minutes as they would be typed. */
export function toDuration(total: number): DurationValues {
  const minutes = total % HOUR;
  return { hours: String((total - minutes) / HOUR), minutes: String(minutes) };
}

/** More than nothing, and at most a day. The error stands on the hours. */
export function requireDuration(t: TFunction) {
  return (values: DurationValues, context: z.RefinementCtx) => {
    const total = durationMinutes(values);
    const wrong =
      total === 0
        ? t('forms.duration.required')
        : total > MINUTES_IN_A_DAY && t('forms.duration.tooLong');
    if (wrong) context.addIssue({ code: 'custom', path: ['hours'], message: wrong });
  };
}

/** The form's field for one the API names: it knows only minutes. */
export function durationField(name: string): string {
  return name === 'minutes' ? 'hours' : name;
}
