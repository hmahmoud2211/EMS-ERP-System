import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { useFormatters, useTimeZone } from '@/localization';
import { wallTimeOf } from '@/utils/zonedTime';

import { useToday } from './useToday';

/** When something happened: "Today, 10:15", or else its date and time. */
export function useMomentText(): (at: string) => string {
  const { t } = useTranslation();
  const format = useFormatters();
  const timeZone = useTimeZone();
  const today = useToday();
  return useCallback(
    (at) =>
      wallTimeOf(at, timeZone).date === today
        ? t('values.todayAt', { time: format.time(at) })
        : format.dateTime(at),
    [t, format, timeZone, today],
  );
}
