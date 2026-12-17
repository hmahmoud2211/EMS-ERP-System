import { type Control, useFieldArray } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { useFormatters } from '@/localization';

import { MAX_STEPS, type PolicyValues } from '../schemas/setUpSchemas';

/** How many days a year, by service: the first step is from the first day, and stays. */
export function usePolicySteps(control: Control<PolicyValues>) {
  const { t } = useTranslation();
  const format = useFormatters();
  const { fields, append, remove } = useFieldArray({ control, name: 'steps' });
  return {
    rows: fields.map(({ id }, index) => ({
      key: id,
      index,
      title:
        index === 0
          ? t('leave.policies.firstStep')
          : t('leave.policies.step', { number: format.number(index + 1) }),
      remove: index === 0 ? null : () => remove(index),
    })),
    add:
      fields.length < MAX_STEPS
        ? () => append({ after_months: '', days: '' }, { shouldFocus: false })
        : null,
  };
}
