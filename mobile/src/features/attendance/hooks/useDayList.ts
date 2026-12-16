import { useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { type DataListQuery, wholeListQuery } from '@/api';
import { useFormatters, useTimeZone } from '@/localization';
import { addMonths, monthOf, monthWindow } from '@/utils/month';
import { addDays, wallTimeOf } from '@/utils/zonedTime';

import type { AttendanceDay } from '../api/attendanceApi';
import { useAttendanceDaysQuery } from './useAttendanceQueries';

// The API answers for 31 days at most (D-104).
const DAYS_AHEAD = 31;

export type DayView = 'recorded' | 'planned';

/**
 * The days of one employee, or one's own (`null`): a month of what was recorded, the latest
 * first, or what is planned from tomorrow on.
 */
export function useDayList(
  employeeId: string | null,
  { allowed = true, firstMonth }: { allowed?: boolean; firstMonth?: string } = {},
) {
  const { t } = useTranslation();
  const format = useFormatters();
  const { date: today } = wallTimeOf(new Date(), useTimeZone());
  const [view, setView] = useState<DayView>('recorded');
  const [month, setMonth] = useState(() => monthOf(firstMonth ?? today));
  const window = monthWindow(month);
  const recorded = view === 'recorded';
  const first = recorded ? window.first : addDays(today, 1);
  const last = recorded ? window.last : addDays(today, DAYS_AHEAD);
  const query = useAttendanceDaysQuery(employeeId, first, last, allowed);
  const items = useMemo(() => {
    const days = query.data?.days ?? [];
    return recorded ? days.filter((day) => day.date <= today).reverse() : days;
  }, [query.data, recorded, today]);
  const list: DataListQuery<AttendanceDay> = wholeListQuery(query, items);
  return {
    today,
    list,
    employee: query.data?.employee,
    tabs: {
      tabs: (['recorded', 'planned'] as const).map((value) => ({
        value,
        label: t(`attendance.days.${value}`),
      })),
      value: view,
      onChange: setView,
    },
    /** Only what was recorded goes by months. */
    month: recorded
      ? {
          title: format.month(month),
          onPrevious: () => setMonth(addMonths(month, -1)),
          onNext: month < monthOf(today) ? () => setMonth(addMonths(month, 1)) : undefined,
        }
      : null,
  };
}
