import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { wholeListQuery } from '@/api';
import { ROUTES } from '@/config/routes';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { useWorkCalendarActions } from './useWorkCalendarActions';
import { useHolidaysQuery, useWorkCalendarId, workCalendars } from './useWorkCalendarQueries';

/** A work calendar with its holidays, which somebody else may look after. */
export function useWorkCalendarScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const workCalendarId = useWorkCalendarId();
  const allowed = can('calendar.view');
  const query = workCalendars.useOne(workCalendarId, allowed);
  const calendar = query.data;
  const holidays = useHolidaysQuery(workCalendarId, calendar !== undefined);
  const manages = can('calendar.holidays.manage');
  return {
    allowed,
    title: calendar ? name(calendar.name_en, calendar.name_ar) : t('calendar.workCalendars.one'),
    query,
    calendar,
    holidays: wholeListQuery(holidays, holidays.data ?? []),
    actions: useWorkCalendarActions(calendar),
    openHoliday: (holidayId: string) =>
      manages
        ? () => router.push({ pathname: ROUTES.holiday, params: { workCalendarId, holidayId } })
        : undefined,
    create: manages
      ? {
          label: t('calendar.holidays.new'),
          onPress: () => router.push({ pathname: ROUTES.newHoliday, params: { workCalendarId } }),
        }
      : null,
  };
}
