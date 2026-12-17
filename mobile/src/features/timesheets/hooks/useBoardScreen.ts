import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { wholeListQuery } from '@/api';
import { ROUTES } from '@/config/routes';
import { useDepartmentFilter } from '@/features/organizations';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { useListSearch } from '@/hooks/useListSearch';
import { joinDetails, useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';
import { addDays } from '@/utils/zonedTime';

import type { BoardItem } from '../api/timesheetsApi';
import { board, useTimesheetSettingsQuery, VIEW } from './useTimesheetQueries';
import { useTimesheetText } from './useTimesheetText';

// The week that has just ended is the one whose sheets are due.
const LAST_WEEK = -1;

/** Who sent the sheet of a week, and who didn't, of those whose timesheets the user may see. */
export function useBoardScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useTimesheetText();
  const statusLabel = useLifecycleLabel();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const settings = useTimesheetSettingsQuery(allowed);
  const [weeks, setWeeks] = useState(LAST_WEEK);
  const [missing, setMissing] = useState<'missing' | null>(null);
  const search = useListSearch();
  const department = useDepartmentFilter();
  const current = settings.data?.current_week;
  const start = current ? addDays(current.starts_on, weeks * 7) : '';
  const list = board.useList(search.term, allowed && current !== undefined, {
    date: start,
    missing: missing !== null,
    ...department.filters,
  });
  return {
    allowed,
    week: {
      title: start && text.week(start, addDays(start, 6)),
      onPrevious: () => setWeeks(weeks - 1),
      onNext: weeks < 0 ? () => setWeeks(weeks + 1) : undefined,
    },
    department,
    missing: {
      label: t('timesheets.board.show'),
      options: [{ value: 'missing' as const, label: t('timesheets.board.missing') }],
      value: missing,
      onChange: setMissing,
    },
    search,
    // Which week it is comes from the settings, so their error is the list's.
    query: current ? list : wholeListQuery<BoardItem>(settings, []),
    filtered: search.filtered || department.filtered || missing !== null,
    onClearFilters: () => {
      search.clear();
      department.clear();
      setMissing(null);
    },
    row: ({ employee, timesheet: sheet }: BoardItem) => {
      const title = text.employee(employee);
      const subtitle = sheet
        ? joinDetails([format.duration(sheet.minutes), sheet.number])
        : employee.employee_code;
      const status = sheet ? statusLabel(sheet.status) : t('timesheets.board.notSent');
      return {
        title,
        subtitle,
        status: sheet?.status ?? null,
        accessibilityLabel: [title, subtitle, status].join(t('app.listSeparator')),
        onPress: sheet
          ? () => router.push({ pathname: ROUTES.timesheet, params: { timesheetId: sheet.id } })
          : undefined,
      };
    },
  };
}
