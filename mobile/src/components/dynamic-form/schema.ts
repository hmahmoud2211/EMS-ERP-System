import type { TFunction } from 'i18next';
import type { Path } from 'react-hook-form';
import { z } from 'zod';

import { checkValue, requiredMessage, requiredPart } from './checks';
import { allFields, type DynamicFormDefinition } from './definition';
import { type FormValues, isEmpty, walkFields } from './state';

/** A dynamic form's React Hook Form values: its fields' values under `values`, as the API's
 * field errors name them (`values.destination`, `values.budget.amount`). */
export interface DynamicFormValues {
  values: FormValues;
}

/**
 * The Zod schema of a form version's values (Rule §14). Hidden fields are skipped. A draft may
 * leave fields empty (`complete: false`); a submission must fill in every required one.
 */
export function dynamicFormSchema(
  t: TFunction,
  form: DynamicFormDefinition,
  { complete }: { complete: boolean },
): z.ZodType<DynamicFormValues, DynamicFormValues> {
  return z
    .object({ values: z.record(z.string(), z.unknown()) })
    .superRefine(({ values }, context) => {
      for (const { field, visible, required } of walkFields(form, values)) {
        const value = values[field.key];
        if (!visible) continue;
        if (isEmpty(field, value)) {
          if (!complete || !required) continue;
          const part = requiredPart(field);
          const path = part ? ['values', field.key, part] : ['values', field.key];
          context.addIssue({ code: 'custom', path, message: requiredMessage(field, t) });
          continue;
        }
        const problem = checkValue(field, value, t);
        if (problem === null) continue;
        const path = ['values', field.key, ...(problem.part ? [problem.part] : [])];
        context.addIssue({ code: 'custom', path, message: problem.message });
      }
    });
}

const PARTS: Partial<Record<string, readonly string[]>> = {
  currency: ['amount', 'currency'],
  date_range: ['start', 'end'],
};

/** Every field error the API may report for the form, for `useApiForm`'s `apiFields`. */
export function dynamicApiFields(form: DynamicFormDefinition): Path<DynamicFormValues>[] {
  return allFields(form).flatMap((field) => {
    const name = `values.${field.key}` as const;
    return [name, ...(PARTS[field.type] ?? []).map((part) => `${name}.${part}` as const)];
  });
}
