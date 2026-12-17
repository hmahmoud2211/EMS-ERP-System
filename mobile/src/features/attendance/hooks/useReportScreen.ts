import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useDepartmentFilter } from '@/features/organizations';
import { useListSearch } from '@/hooks/useListSearch';
import { useToday } from '@/hooks/useToday';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import { addMonths, monthOf, monthWindow } from '@/utils/month';

import type { ReportItem } from '../api/attendanceApi';
import { report } from './useAttendanceQueries';

const DAYS = ['absent', 'incomplete', 'unrecorded'] as const;

/** What a month came to for everybody whose attendance the user may see. */
export function useReportScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const allowed = can('attendance.view');
  const thisMonth = monthOf(useToday());
  const [month, setMonth] = useState(thisMonth);
  const { first, last } = monthWindow(month);
  const search = useListSearch();
  const department = useDepartmentFilter();
  const spent = (figure: 'late' | 'early' | 'overtime', minutes: number) =>
    minutes > 0 && t(`attendance.short.${figure}`, { duration: format.duration(minutes) });
  return {
    allowed,
    month: {
      title: format.month(month),
      onPrevious: () => setMonth(addMonths(month, -1)),
      onNext: month < thisMonth ? () => setMonth(addMonths(month, 1)) : undefined,
    },
    department,
    search,
    query: report.useList(search.term, allowed, {
      start_date: first,
      end_date: last,
      ...department.filters,
    }),
    filtered: search.filtered || department.filtered,
    onClearFilters: () => {
      search.clear();
      department.clear();
    },
    row: (item: ReportItem) => ({
      title: name(item.employee.full_name_en, item.employee.full_name_ar),
      subtitle: joinDetails([
        t('attendance.report.attended', {
          days: format.number(item.attended_days),
          planned: format.days(String(item.planned_days)),
        }),
        format.duration(item.worked_minutes),
      ]),
      // Only what there is any of: most people have nothing here.
      meta:
        joinDetails([
          // A decimal, as half a day may be taken off.
          Number(item.leave_days) > 0 &&
            t('attendance.report.leave', { days: format.decimal(item.leave_days) }),
          ...DAYS.map(
            (kind) =>
              item[`${kind}_days`] > 0 &&
              t(`attendance.report.${kind}`, { days: format.number(item[`${kind}_days`]) }),
          ),
          spent('late', item.late_minutes),
          spent('early', item.early_leave_minutes),
          spent('overtime', item.overtime_minutes),
        ]) || undefined,
      onPress: () =>
        router.push({
          pathname: ROUTES.employeeAttendanceDays,
          params: { employeeId: item.employee.id, month },
        }),
    }),
  };
}
