import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import { readCalendarDate } from '@/utils/calendarDate';

import { useDayList } from './useDayList';

/** One employee's days, for whoever may see them (`attendance.view`). */
export function useEmployeeDaysScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  // From the report, the month it showed.
  const { employeeId = '', month } = useLocalSearchParams<{
    employeeId: string;
    month?: string;
  }>();
  const allowed = can('attendance.view');
  const days = useDayList(employeeId, {
    allowed: allowed && employeeId !== '',
    firstMonth: readCalendarDate(month) || undefined,
  });
  const { employee } = days;
  return {
    allowed,
    title: employee
      ? name(employee.full_name_en, employee.full_name_ar)
      : t('attendance.days.title'),
    days,
    open: (date: string) =>
      router.push({ pathname: ROUTES.employeeAttendanceDay, params: { employeeId, date } }),
  };
}
