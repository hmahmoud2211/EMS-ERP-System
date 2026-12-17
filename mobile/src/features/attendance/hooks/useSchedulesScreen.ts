import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';

import type { ScheduleListItem } from '../api/setUpApi';
import { isWeekly } from '../utils/scheduleValues';
import { schedules } from './useSetUpQueries';
import { MANAGE_SCHEDULES } from './useShiftScreens';

/** The work schedules; each opens on its days. */
export function useSchedulesScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  return useRecordList<ScheduleListItem>({
    view: 'attendance.view',
    useList: schedules.useList,
    describe: (schedule) => ({
      title: name(schedule.name_en, schedule.name_ar),
      subtitle: joinDetails([
        schedule.code,
        isWeekly(schedule)
          ? t('attendance.schedules.weekly')
          : t('attendance.schedules.cycle', { days: format.days(String(schedule.cycle_days)) }),
      ]),
      inactive: schedule.status === 'inactive',
    }),
    open: { permission: 'attendance.view', route: ROUTES.workSchedule, param: 'scheduleId' },
    create: {
      permission: MANAGE_SCHEDULES,
      route: ROUTES.newWorkSchedule,
      label: 'attendance.schedules.new',
    },
  });
}
