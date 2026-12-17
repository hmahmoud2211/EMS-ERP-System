import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { joinDetails, useFormatters, useLocalizedName } from '@/localization';
import { weekdayOf } from '@/utils/month';

import type { AttendanceDay, Stay } from '../api/attendanceApi';
import { dayFigures } from '../utils/dayStatus';

/** The words for a day at work: its date, its plan, its check-ins, and what they came to. */
export function useDayText() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  return useMemo(() => {
    const hours = (start: string, end: string) => t('attendance.hours', { start, end });
    const date = (value: string) =>
      t('attendance.date', {
        weekday: format.weekday(weekdayOf(value), 'short'),
        date: format.calendarDate(value),
      });
    const plan = (day: AttendanceDay): string => {
      const { work, holiday, time_off: timeOff } = day;
      const leave = timeOff && t(`attendance.plan.leave.${timeOff}`);
      const off = holiday
        ? t(holiday.is_half_day ? 'attendance.plan.halfHoliday' : 'attendance.plan.holiday', {
            name: name(holiday.name_en, holiday.name_ar),
          })
        : null;
      if (work) {
        const shift = work.shift && name(work.shift.name_en, work.shift.name_ar);
        return joinDetails([
          hours(format.clockTime(work.start_time), format.clockTime(work.end_time)),
          shift,
          off,
          leave,
        ]);
      }
      return (
        leave ?? off ?? t(day.kind === null ? 'attendance.plan.none' : 'attendance.plan.dayOff')
      );
    };
    const times = (stay: Pick<Stay, 'check_in_at' | 'check_out_at'>) =>
      hours(
        format.time(stay.check_in_at),
        stay.check_out_at ? format.time(stay.check_out_at) : t('attendance.noCheckOut'),
      );
    return {
      date,
      plan,
      times,
      /** A list's second line: what was recorded, or else the plan. */
      summary: (day: AttendanceDay): string => {
        const { attendance } = day;
        if (!attendance || attendance.stays.length === 0) return plan(day);
        const figures = dayFigures(day, ['worked', 'late', 'early', 'overtime']);
        return joinDetails([
          ...attendance.stays.slice(0, 2).map(times),
          ...figures.map(({ figure, minutes }) =>
            figure === 'worked'
              ? format.duration(minutes)
              : t(`attendance.short.${figure}`, { duration: format.duration(minutes) }),
          ),
        ]);
      },
    };
  }, [t, format, name]);
}
