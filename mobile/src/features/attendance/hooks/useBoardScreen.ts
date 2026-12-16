import { router } from 'expo-router';
import { useState } from 'react';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useLocalizedName, useTimeZone } from '@/localization';
import { usePermissions } from '@/permissions';
import { addDays, wallTimeOf } from '@/utils/zonedTime';

import type { BoardItem } from '../api/attendanceApi';
import { board } from './useAttendanceQueries';
import { useDayText } from './useDayText';
import { useDepartmentFilter } from './useDepartmentFilter';

/** One day of everybody whose attendance the user may see: today first. */
export function useBoardScreen() {
  const name = useLocalizedName();
  const text = useDayText();
  const { can } = usePermissions();
  const allowed = can('attendance.view');
  const { date: today } = wallTimeOf(new Date(), useTimeZone());
  const [date, setDate] = useState(today);
  const search = useListSearch();
  const department = useDepartmentFilter();
  return {
    allowed,
    today,
    day: {
      title: text.date(date),
      onPrevious: () => setDate(addDays(date, -1)),
      // What is planned shows too, such as tomorrow's night shift.
      onNext: () => setDate(addDays(date, 1)),
    },
    /** The way back to today, from another day. */
    backToToday: date === today ? null : () => setDate(today),
    department,
    search,
    query: board.useList(search.term, allowed, { date, ...department.filters }),
    filtered: search.filtered || department.filtered,
    onClearFilters: () => {
      search.clear();
      department.clear();
    },
    row: ({ employee, day }: BoardItem) => ({
      title: name(employee.full_name_en, employee.full_name_ar),
      day,
      open: () =>
        router.push({
          pathname: ROUTES.employeeAttendanceDay,
          params: { employeeId: employee.id, date: day.date },
        }),
    }),
  };
}
