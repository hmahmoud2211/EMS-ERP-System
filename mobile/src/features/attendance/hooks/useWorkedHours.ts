import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import type { ChartBar, TrendTextProps } from '@/components';
import { useToday } from '@/hooks/useToday';
import { useFormatters } from '@/localization';
import { weekdayOf } from '@/utils/month';
import { addDays } from '@/utils/zonedTime';

import type { AttendanceDay } from '../api/attendanceApi';
import { dayStatus } from '../utils/dayStatus';
import { useAttendanceDaysQuery } from './useAttendanceQueries';
import { useDayText } from './useDayText';

// The API answers for 31 days at most (D-104).
const MOST = 31;
const DAYS_IN_WEEK = 7;

const minutesOf = (day: AttendanceDay) => day.attendance?.worked_minutes ?? null;
const total = (days: readonly AttendanceDay[]) =>
  days.reduce((sum, day) => sum + (minutesOf(day) ?? 0), 0);
const isRecorded = (days: readonly AttendanceDay[]) => days.some((day) => day.attendance !== null);

/**
 * The user's own hours at work on each of the last `span` days, until yesterday, as today's aren't
 * over; and how they compare with as many days before, where one request has both and something
 * was recorded on those.
 */
export function useWorkedHours(span: number) {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useDayText();
  const today = useToday();
  const since = addDays(today, -span);
  const compared = span * 2 <= MOST;
  const first = compared ? addDays(since, -span) : since;
  const query = useAttendanceDaysQuery(null, first, addDays(today, -1));
  const { data } = query;
  return useMemo(() => {
    const days = data?.days ?? [];
    const shown = days.filter(({ date }) => date >= since);
    const before = days.filter(({ date }) => date < since);
    // Every weekday under a week's bars; under more, the day of the month, once a week.
    const label = (date: string, index: number) => {
      if (span <= DAYS_IN_WEEK) return format.weekday(weekdayOf(date), 'short');
      const isNamed = (shown.length - 1 - index) % DAYS_IN_WEEK === 0;
      return isNamed ? format.number(Number(date.slice(-2))) : '';
    };
    const bars: ChartBar[] = shown.map((day, index) => {
      const value = minutesOf(day);
      const figure =
        value === null ? t(`attendance.status.${dayStatus(day, today)}`) : format.duration(value);
      return {
        key: day.date,
        label: label(day.date, index),
        value,
        detail: t('dashboard.statLabel', { label: text.date(day.date), value: figure }),
      };
    });
    const more = total(shown) - total(before);
    const direction = more === 0 ? 'flat' : more > 0 ? 'up' : 'down';
    const trend: TrendTextProps | null =
      compared && isRecorded(before)
        ? {
            direction,
            label: t(`attendance.hoursChart.${direction}`, {
              duration: format.duration(Math.abs(more)),
              days: format.days(String(span)),
            }),
          }
        : null;
    return {
      query,
      bars,
      /** Nothing was recorded on any of them. */
      empty: !isRecorded(shown),
      total: format.duration(total(shown)),
      trend,
      caption: t('attendance.hoursChart.period', { days: format.days(String(span)) }),
    };
  }, [query, data, since, compared, span, today, text, format, t]);
}
