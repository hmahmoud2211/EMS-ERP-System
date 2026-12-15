import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';
import { useLocalizedName } from '@/localization';

import type { WorkCalendarRead } from '../api/workCalendarsApi';
import { workCalendars } from './useWorkCalendarQueries';

/** The organization's work calendars, the default one marked. */
export function useWorkCalendarsScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  return useRecordList<WorkCalendarRead>({
    view: 'calendar.view',
    useList: workCalendars.useList,
    describe: (item) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: [
        item.is_default && t('calendar.workCalendars.default'),
        t('calendar.workCalendars.dayCount', { count: item.days.length }),
      ]
        .filter(Boolean)
        .join(' · '),
      inactive: false,
    }),
    open: {
      permission: 'calendar.view',
      route: ROUTES.workCalendar,
      param: 'workCalendarId',
    },
    create: {
      permission: 'calendar.work_calendars.manage',
      route: ROUTES.newWorkCalendar,
      label: 'calendar.workCalendars.new',
    },
  });
}
