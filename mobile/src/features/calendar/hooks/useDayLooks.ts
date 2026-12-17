import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import type { MonthDayLook } from '@/components';
import { useLocalizedName } from '@/localization';

import { useCalendarDaysQuery } from './useCalendarQueries';

const WORKED = { off: false, holiday: false, notes: [] };

/** How a `MonthGrid` shows the holidays and days off of some weeks, and what is said of one under
 * it. A month works without them, so no error shows. */
export function useDayLooks(from: string, to: string, enabled: boolean) {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { data } = useCalendarDaysQuery(from, to, enabled);
  return useMemo(() => {
    const days = new Map(data?.days.map((day) => [day.date, day]));
    return {
      lookOf: (date: string): Omit<MonthDayLook, 'marked'> => {
        const day = days.get(date);
        if (!day) return WORKED;
        const off = day.kind === 'day_off' || day.kind === 'holiday';
        const { holiday } = day;
        const notes = holiday
          ? [name(holiday.name_en, holiday.name_ar)]
          : off
            ? [t('calendar.dayOff')]
            : [];
        return { off, holiday: holiday !== null, notes };
      },
      noteOf: (date: string): string | null => {
        const day = days.get(date);
        if (!day) return null;
        const { holiday, kind } = day;
        if (!holiday) return kind === 'day_off' ? t('calendar.dayOff') : null;
        return t(kind === 'half_holiday' ? 'calendar.halfHoliday' : 'calendar.holiday', {
          name: name(holiday.name_en, holiday.name_ar),
        });
      },
    };
  }, [data, t, name]);
}
