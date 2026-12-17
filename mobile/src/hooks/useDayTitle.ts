import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { useFormatters } from '@/localization';
import { weekdayOf } from '@/utils/month';

/** A calendar date with its weekday, such as "Sun, 6 Dec 2026", where a row stands for a day. */
export function useDayTitle(): (date: string) => string {
  const { t } = useTranslation();
  const format = useFormatters();
  return useCallback(
    (date) =>
      t('values.weekdayDate', {
        weekday: format.weekday(weekdayOf(date), 'short'),
        date: format.calendarDate(date),
      }),
    [t, format],
  );
}
