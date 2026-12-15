import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import type { DynamicField } from '@/components';
import { useFormatters, useLocalizedName } from '@/localization';

import type { RequestRead } from '../api/approvalsApi';

type Names = RequestRead['names'];

const text = (value: unknown): string | null =>
  typeof value === 'string' && value !== '' ? value : null;

/**
 * A request's stored value as its reader sees it: an option's label, a person's name, an amount
 * or a date in the user's own format. Null when the field was left empty.
 */
export function useFieldValue(): (
  field: DynamicField,
  value: unknown,
  names: Names,
) => string | null {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  return useCallback(
    (field, value, names) => {
      const option = (chosen: unknown) => {
        const found = field.options?.find((each) => each.value === chosen);
        return found ? name(found.label_en, found.label_ar) : text(chosen);
      };
      const plain = text(value);
      switch (field.type) {
        case 'checkbox':
        case 'switch':
          return typeof value === 'boolean' ? t(value ? 'values.yes' : 'values.no') : null;
        case 'multi_select':
          return Array.isArray(value)
            ? value.map(option).filter(Boolean).join(t('app.listSeparator'))
            : null;
        case 'currency': {
          const money = (value ?? {}) as { amount?: string; currency?: string };
          return money.amount && money.currency ? format.money(money.amount, money.currency) : null;
        }
        case 'date_range': {
          const range = (value ?? {}) as { start?: string; end?: string };
          return range.start && range.end
            ? t('values.range', {
                start: format.calendarDate(range.start),
                end: format.calendarDate(range.end),
              })
            : null;
        }
        case 'employee':
        case 'department': {
          const named = plain ? names[plain] : undefined;
          return named ? name(named.name_en, named.name_ar) : null;
        }
        default:
      }
      if (plain === null) return null;
      if (field.type === 'select' || field.type === 'radio') return option(plain);
      if (field.type === 'number') return format.decimal(plain);
      if (field.type === 'date') return format.calendarDate(plain);
      if (field.type === 'time') return format.clockTime(plain);
      return plain;
    },
    [t, format, name],
  );
}
