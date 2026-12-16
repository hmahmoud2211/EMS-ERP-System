import { useFieldArray, type UseFormReturn, useFormState, useWatch } from 'react-hook-form';

import { useFormatters } from '@/localization';
import { toWholeNumber } from '@/validation/fields';

import type { ScheduleValues } from '../schemas/setUpSchemas';
import { nextRun } from '../utils/scheduleValues';

/** The runs of days a cycle is made of, each with the days of the cycle it covers. */
export function useScheduleRuns({ control }: UseFormReturn<ScheduleValues>) {
  const format = useFormatters();
  const { fields, append, remove } = useFieldArray({ control, name: 'runs' });
  const runs = useWatch({ control, name: 'runs' });
  const { errors } = useFormState({ control, name: 'runs' });
  /** How many days the first `count` runs cover. */
  const covered = (count: number) =>
    runs.slice(0, count).reduce((days, run) => days + (toWholeNumber(run.length) ?? 0), 0);
  return {
    rows: fields.map((field, index) => {
      const first = covered(index) + 1;
      return {
        key: field.id,
        index,
        run: runs[index] ?? field,
        first: format.number(first),
        last: format.number(Math.max(first, covered(index + 1))),
        remove: fields.length > 1 ? () => remove(index) : null,
      };
    }),
    /** How many days until it starts again. */
    total: format.number(covered(runs.length)),
    add: () => append(nextRun(runs.at(-1)), { shouldFocus: false }),
    error: errors.runs?.root?.message ?? errors.runs?.message,
  };
}
