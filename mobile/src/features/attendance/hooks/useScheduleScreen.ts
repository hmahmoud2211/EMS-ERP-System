import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useStatusActions } from '@/hooks/useStatusActions';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { WEEKDAYS } from '@/utils/month';

import { type ScheduleRead, schedulesApi } from '../api/setUpApi';
import { isWeekly, runsOf } from '../utils/scheduleValues';
import { schedules } from './useSetUpQueries';
import { MANAGE_SCHEDULES } from './useShiftScreens';

/** One work schedule, with what is worked on each of its days. */
export function useScheduleScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const { scheduleId = '' } = useLocalSearchParams<{ scheduleId: string }>();
  const allowed = can('attendance.view');
  const manages = can(MANAGE_SCHEDULES);
  const query = schedules.useOne(scheduleId, allowed);
  const schedule = query.data;
  const title = schedule ? name(schedule.name_en, schedule.name_ar) : '';
  const status = useStatusActions({
    api: schedulesApi,
    refresh: schedules.keys.all,
    record: schedule,
    name: title,
    allowed: manages,
    deletable: true,
    onDeleted: () => goBack(ROUTES.workSchedules),
  });
  const edit: ActionItem = {
    key: 'edit',
    label: t('actions.edit'),
    icon: 'pencil-outline',
    onPress: () => router.push({ pathname: ROUTES.editWorkSchedule, params: { scheduleId } }),
  };
  const work = (day: ScheduleRead['days'][number] | undefined) =>
    day
      ? joinDetails([
          t('attendance.hours', {
            start: format.clockTime(day.shift.start_time),
            end: format.clockTime(day.shift.end_time),
          }),
          name(day.shift.name_en, day.shift.name_ar),
          t(`attendance.modes.${day.work_mode}`),
        ])
      : t('attendance.plan.dayOff');
  const days = (each: ScheduleRead) => {
    const on = (day: number) => work(each.days.find((one) => one.day === day));
    if (isWeekly(each)) {
      return WEEKDAYS.map((day) => ({ label: format.weekday(day), value: on(day) }));
    }
    let first = 1;
    return runsOf(each, name).map((run) => {
      const last = first + Number(run.length) - 1;
      const row = {
        label: t('attendance.schedules.daysFromTo', {
          first: format.number(first),
          last: format.number(last),
        }),
        value: on(first),
      };
      first = last + 1;
      return row;
    });
  };
  return {
    allowed,
    query,
    title: title || t('attendance.schedules.one'),
    schedule,
    days: schedule ? days(schedule) : [],
    cycle:
      schedule && schedule.cycle_starts_on !== null
        ? {
            days: format.number(schedule.cycle_days),
            startsOn: format.calendarDate(schedule.cycle_starts_on),
          }
        : null,
    actions: manages && schedule ? [edit, ...status] : [],
  };
}
