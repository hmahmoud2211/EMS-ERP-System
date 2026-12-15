import type { TFunction } from 'i18next';
import { z } from 'zod';

import { type ConditionFact, conditionProblems, type ConditionValues } from './conditionRows';

/** A form's condition field: its rows must be filled in, whatever facts they test. */
export function conditionField(t: TFunction, facts: readonly ConditionFact[]) {
  return z.custom<ConditionValues>().superRefine((values, context) => {
    for (const { row, part, reason } of conditionProblems(values, facts)) {
      const message = t(reason === 'number' ? 'validation.number' : 'validation.required');
      context.addIssue({ code: 'custom', path: ['rows', row, part], message });
    }
  });
}
