import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useLocalizedName, useTimeZone } from '@/localization';
import { usePermissions } from '@/permissions';
import { readCalendarDate } from '@/utils/calendarDate';
import { wallTimeOf } from '@/utils/zonedTime';

import { isOver } from '../utils/dayStatus';
import { useAttendanceDaysQuery } from './useAttendanceQueries';
import { useDayText } from './useDayText';

/**
 * One day at work: one's own, with its correction and overtime to ask for, or somebody else's
 * (the route names them), which HR may enter.
 */
export function useDayScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const text = useDayText();
  const { can, moduleOn } = usePermissions();
  const params = useLocalSearchParams<{ employeeId?: string; date: string }>();
  const { employeeId = null } = params;
  const date = readCalendarDate(params.date);
  const { date: today } = wallTimeOf(new Date(), useTimeZone());
  const own = employeeId === null;
  const allowed = own ? moduleOn('attendance') : can('attendance.view');
  const query = useAttendanceDaysQuery(employeeId, date, date, allowed && date !== '');
  const day = query.data?.days[0];
  const employee = query.data?.employee;
  const actions: ActionItem[] = [];
  if (day && own && moduleOn('approvals')) {
    if (isOver(day, today)) {
      actions.push({
        key: 'correct',
        label: t('attendance.corrections.new'),
        icon: 'pencil-outline',
        onPress: () => router.push({ pathname: ROUTES.newAttendanceCorrection, params: { date } }),
      });
    }
    actions.push({
      key: 'overtime',
      label: t('attendance.overtime.new'),
      icon: 'timer-plus-outline',
      onPress: () => router.push({ pathname: ROUTES.newOvertimeRequest, params: { date } }),
    });
  }
  if (day && !own && can('attendance.records.manage') && isOver(day, today)) {
    actions.push({
      key: 'enter',
      label: t('attendance.entries.new'),
      icon: 'pencil-outline',
      onPress: () =>
        router.push({ pathname: ROUTES.newAttendanceEntry, params: { employeeId, date } }),
    });
  }
  return {
    allowed,
    title: date ? text.date(date) : t('attendance.days.title'),
    /** Whose day it is, when it isn't one's own. */
    employee: own || !employee ? null : name(employee.full_name_en, employee.full_name_ar),
    query,
    // Before they joined, or after they left, there is no day.
    missing: date === '' || (query.data !== undefined && day === undefined),
    day,
    today,
    actions,
  };
}
