import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { isNotFound } from '@/api';
import { ROUTES } from '@/config/routes';
import { useToday } from '@/hooks/useToday';
import { joinDetails, useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import type { TimesheetItem } from '../api/timesheetsApi';
import { ownTimesheets, timesheets, useOwnWeekQuery, VIEW } from './useTimesheetQueries';
import { useTimesheetText } from './useTimesheetText';

const LISTS = { mine: ownTimesheets, all: timesheets };
// A sheet is never cancelled: one that is withdrawn is a draft again.
const STATUSES = ['draft', 'in_review', 'returned', 'rejected', 'approved'];

/** One's own weeks, drafts included, and the sheets of the employees one may see. */
export function useTimesheetListScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useTimesheetText();
  const { can, moduleOn } = usePermissions();
  const enabled = moduleOn('timesheets');
  const { error } = useOwnWeekQuery(useToday(), enabled);
  return {
    enabled,
    views: { mine: !isNotFound(error), all: can(VIEW) },
    lists: LISTS,
    statuses: STATUSES,
    describe: (item: TimesheetItem, own: boolean) => {
      const week = text.week(item.week_starts_on, item.week_ends_on);
      const duration = format.duration(item.minutes);
      return {
        title: own ? week : text.employee(item.employee),
        subtitle: own ? duration : joinDetails([week, duration]),
        meta: item.number ?? t('timesheets.list.notSent'),
      };
    },
    // A draft is one's own, to go on with.
    open: ({ id, status, week_starts_on: day }: TimesheetItem) =>
      router.push(
        status === 'draft'
          ? { pathname: ROUTES.timesheetWeek, params: { day } }
          : { pathname: ROUTES.timesheet, params: { timesheetId: id } },
      ),
    // A week begins with its first entry, not with a sheet.
    create: null,
  };
}
