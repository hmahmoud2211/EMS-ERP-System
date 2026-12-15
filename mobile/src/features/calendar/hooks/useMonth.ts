import { useMemo, useState } from 'react';

import { wholeListQuery } from '@/api';
import { useTimeZone } from '@/localization';
import { wallTimeOf } from '@/utils/zonedTime';

import { eventsByDay } from '../utils/eventDays';
import { addMonths, monthOf, weeksOf } from '../utils/month';
import { useCalendarDaysQuery, useEventsBetweenQuery } from './useCalendarQueries';

/** A month of the calendar, and the events of the day chosen in it. */
export function useMonth(day: string, onDay: (day: string) => void) {
  const timeZone = useTimeZone();
  const today = wallTimeOf(new Date(), timeZone).date;
  const [month, setMonth] = useState(() => monthOf(day));
  const weeks = useMemo(() => weeksOf(month), [month]);
  const from = weeks[0]?.[0] ?? month;
  const to = weeks.at(-1)?.at(-1) ?? month;
  const query = useEventsBetweenQuery(from, to, true);
  const planned = useMemo(
    () => eventsByDay(query.data ?? [], from, to, timeZone),
    [query.data, from, to, timeZone],
  );
  const { data: calendar } = useCalendarDaysQuery(from, to, true);
  const kinds = useMemo(() => new Map(calendar?.days.map((item) => [item.date, item])), [calendar]);
  const show = (shown: string, chosen: string) => {
    setMonth(shown);
    onDay(chosen);
  };
  return {
    month,
    weeks,
    today,
    planned,
    kinds,
    /** A day of a neighbouring month turns to that month. */
    choose: (chosen: string) => show(monthOf(chosen), chosen),
    turn: (months: number) => {
      const next = addMonths(month, months);
      show(next, next === monthOf(today) ? today : next);
    },
    dayList: wholeListQuery(query, planned.get(day) ?? []),
  };
}
