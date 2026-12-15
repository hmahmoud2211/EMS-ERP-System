import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { useFormatters } from '@/localization';

import type { Condition } from '../dynamic-form/definition';
import { type ConditionFact, type ConditionRow, toConditionValues } from './conditionRows';

/**
 * A condition in words, such as "Amount is at least EGP 50,000.00 and Department is one of
 * Engineering"; null for always.
 */
export function useConditionText() {
  const { t } = useTranslation();
  const format = useFormatters();
  return useCallback(
    (condition: Condition | null | undefined, facts: readonly ConditionFact[]): string | null => {
      const { match, rows } = toConditionValues(condition, facts);
      if (match === 'always') return null;
      if (match === 'other') return t('conditions.elsewhere');
      const sentence = (row: ConditionRow) => {
        const fact = facts.find((each) => each.name === row.fact);
        const chosen = row.values.map(
          (value) => fact?.options?.find((option) => option.value === value)?.label ?? value,
        );
        const typed = row.currency
          ? format.money(row.text, row.currency)
          : fact?.kind === 'decimal'
            ? format.decimal(row.text)
            : row.text;
        return t(`conditions.sentences.${row.op as 'eq'}`, {
          fact: fact?.label,
          value: chosen.length > 0 ? chosen.join(t('app.listSeparator')) : typed,
        });
      };
      return rows.map(sentence).join(t(match === 'any' ? 'conditions.or' : 'conditions.and'));
    },
    [t, format],
  );
}
