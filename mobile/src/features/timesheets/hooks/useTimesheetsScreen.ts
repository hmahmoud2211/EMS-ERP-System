import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { isNotFound } from '@/api';
import type { HubSection } from '@/components';
import { ROUTES } from '@/config/routes';
import { useHubSections } from '@/hooks/useHubSections';
import { useToday } from '@/hooks/useToday';
import { usePermissions } from '@/permissions';

import { TIMESHEET_LINKS } from '../constants/timesheetLinks';
import { totalMinutes } from '../utils/weeks';
import { useOwnWeek } from './useOwnWeek';
import { useTimesheetText } from './useTimesheetText';
import { VIEW } from './useTimesheetQueries';

/** The module's home: one's own week now, the weeks before it, and what the user may see of
 * everyone's. */
export function useTimesheetsScreen() {
  const { t } = useTranslation();
  const text = useTimesheetText();
  const { can, moduleOn } = usePermissions();
  const today = useToday();
  const allowed = moduleOn('timesheets');
  const { week, query, error } = useOwnWeek(today, allowed);
  // Somebody who only runs the system has no weeks of their own.
  const employee = !isNotFound(error);
  const { sections } = useHubSections(TIMESHEET_LINKS);
  const history: HubSection = {
    key: 'history',
    group: t(employee ? 'timesheets.hub.mine' : 'timesheets.hub.team'),
    title: t('timesheets.list.title'),
    icon: 'clipboard-text-clock-outline',
    onPress: () => router.push(ROUTES.timesheetList),
  };
  return {
    allowed,
    employee,
    query,
    week,
    summary: week && {
      week: text.week(week.startsOn, week.endsOn),
      minutes: totalMinutes(week.entries),
      status: week.sheet?.status,
    },
    open: () => router.push({ pathname: ROUTES.timesheetWeek, params: { day: today } }),
    add: week?.canChange
      ? () =>
          router.push({
            pathname: ROUTES.newTimesheetEntry,
            params: { day: week.startsOn, date: today },
          })
      : null,
    sections: employee || can(VIEW) ? [history, ...sections] : sections,
  };
}
