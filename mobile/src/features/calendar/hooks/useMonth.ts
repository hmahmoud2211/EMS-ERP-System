import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { wholeListQuery } from '@/api';
import type { MonthDayLook } from '@/components';
import { useMonthWeeks } from '@/hooks/useMonthWeeks';
import { useTimeZone } from '@/localization';

import { eventsByDay } from '../utils/eventDays';
import { useEventsBetweenQuery } from './useCalendarQueries';
import { useDayLooks } from './useDayLooks';

/** A month of the calendar, and the events of the day chosen in it. */
export function useMonth(day: string, onDay: (day: string) => void) {
  const { t } = useTranslation();
  const timeZone = useTimeZone();
  const grid = useMonthWeeks(day, onDay);
  const { from, to } = grid;
  const query = useEventsBetweenQuery(from, to, true);
  const planned = useMemo(
    () => eventsByDay(query.data ?? [], from, to, timeZone),
    [query.data, from, to, timeZone],
  );
  const looks = useDayLooks(from, to, true);
  return {
    grid,
    lookOf: (date: string): MonthDayLook => {
      const look = looks.lookOf(date);
      const count = planned.get(date)?.length ?? 0;
      const notes = count > 0 ? [...look.notes, t('calendar.eventCount', { count })] : look.notes;
      return { ...look, marked: count > 0, notes };
    },
    note: looks.noteOf(day),
    query: wholeListQuery(query, planned.get(day) ?? []),
  };
}
