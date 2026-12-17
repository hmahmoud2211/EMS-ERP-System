import { useMemo, useState } from 'react';

import { useToday } from '@/hooks/useToday';
import { addMonths, monthOf, weeksOf } from '@/utils/month';

/** The month that a `MonthGrid` shows around the chosen day, in whole weeks. */
export function useMonthWeeks(day: string, onDay: (day: string) => void) {
  const today = useToday();
  const [month, setMonth] = useState(() => monthOf(day));
  const weeks = useMemo(() => weeksOf(month), [month]);
  const show = (shown: string, chosen: string) => {
    setMonth(shown);
    onDay(chosen);
  };
  return {
    month,
    weeks,
    today,
    /** The first and last day shown, of the neighbouring months where the weeks reach into them. */
    from: weeks[0]?.[0] ?? month,
    to: weeks.at(-1)?.at(-1) ?? month,
    /** A day of a neighbouring month turns to that month. */
    choose: (chosen: string) => show(monthOf(chosen), chosen),
    turn: (months: number) => {
      const next = addMonths(month, months);
      show(next, next === monthOf(today) ? today : next);
    },
  };
}
export type MonthWeeks = ReturnType<typeof useMonthWeeks>;
