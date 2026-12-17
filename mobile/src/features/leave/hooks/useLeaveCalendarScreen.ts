import { router } from 'expo-router';
import { useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { wholeListQuery } from '@/api';
import type { MonthDayLook } from '@/components';
import { ROUTES } from '@/config/routes';
import { useDayLooks } from '@/features/calendar';
import { useMonthWeeks } from '@/hooks/useMonthWeeks';
import { useToday } from '@/hooks/useToday';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import type { AwayEntry } from '../api/leaveApi';
import { awayByDay } from '../utils/leaveDays';
import { leaveCalendar } from './useLeaveQueries';
import { useLeaveText } from './useLeaveText';

/** Who is away on each day of a month, of the employees the user may see. Never what for. */
export function useLeaveCalendarScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useLeaveText();
  const { can } = usePermissions();
  const allowed = can('leave.calendar.view');
  const [day, setDay] = useState(useToday());
  const grid = useMonthWeeks(day, setDay);
  const { from, to } = grid;
  const query = leaveCalendar.useAll(allowed, { start_date: from, end_date: to });
  const away = useMemo(() => awayByDay(query.data ?? [], from, to), [query.data, from, to]);
  const looks = useDayLooks(from, to, allowed && can('calendar.view'));
  const opens = can('leave.view');
  return {
    allowed,
    month: {
      day,
      grid,
      lookOf: (date: string): MonthDayLook => {
        const look = looks.lookOf(date);
        const count = away.get(date)?.length ?? 0;
        const notes =
          count > 0
            ? [...look.notes, t('leave.calendar.count', { number: format.number(count) })]
            : look.notes;
        return { ...look, marked: count > 0, notes };
      },
      note: looks.noteOf(day),
      query: wholeListQuery(query, away.get(day) ?? []),
    },
    row: (entry: AwayEntry) => ({
      title: text.employee(entry.employee),
      subtitle: text.span(entry),
      status: entry.status,
      onPress: opens
        ? () => router.push({ pathname: ROUTES.leaveRequest, params: { leaveRequestId: entry.id } })
        : undefined,
    }),
  };
}
