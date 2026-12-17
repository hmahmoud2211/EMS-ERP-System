import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ListFilters } from '@/api';
import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';

import {
  type ScheduleAssignment,
  type ShiftAssignment,
  shiftAssignmentsApi,
} from '../api/setUpApi';
import { AFTER_PLAN_CHANGE, scheduleAssignments, shiftAssignments } from './useSetUpQueries';

type Assignment = ScheduleAssignment | ShiftAssignment;

/** What both kinds say: whose it is, from when to when, and where. */
function useAssignmentText() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  return {
    title: ({ employee }: Assignment) => name(employee.full_name_en, employee.full_name_ar),
    named: name,
    period: ({ starts_on: start, ends_on: end }: Assignment) => {
      const first = format.calendarDate(start);
      if (end === null) return t('attendance.assignments.from', { date: first });
      return end === start
        ? first
        : t('values.range', { start: first, end: format.calendarDate(end) });
    },
    place: ({ business_location: place }: Assignment) =>
      place && name(place.name_en, place.name_ar),
  };
}

/** Who works which schedule; each opens to be changed, for whoever may. */
export function useScheduleAssignmentList(
  filters: ListFilters,
  allowed: boolean,
  manages: boolean,
) {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useAssignmentText();
  return {
    query: scheduleAssignments.useList('', allowed, filters),
    empty: {
      title: t('attendance.assignments.empty'),
      message: t('attendance.assignments.emptyMessage'),
    },
    row: (item: ScheduleAssignment) => {
      const { work_schedule: schedule, cycle_offset: offset } = item;
      return {
        title: text.title(item),
        subtitle: joinDetails([
          text.named(schedule.name_en, schedule.name_ar),
          offset > 0 && t('attendance.assignments.ahead', { days: format.days(String(offset)) }),
          text.place(item),
        ]),
        meta: text.period(item),
        onPress: manages
          ? () =>
              router.push({
                pathname: ROUTES.scheduleAssignment,
                params: { assignmentId: item.id, employeeId: item.employee.id },
              })
          : undefined,
      };
    },
  };
}

/** Who has another shift for some days. One isn't changed: it is taken away, or another given. */
export function useShiftAssignmentList(filters: ListFilters, allowed: boolean, manages: boolean) {
  const { t } = useTranslation();
  const text = useAssignmentText();
  const removal = useRecordAction(
    (id: string) => shiftAssignmentsApi.remove(id),
    AFTER_PLAN_CHANGE,
  );
  const remove = (item: ShiftAssignment) =>
    removal.run({
      send: item.id,
      confirm: {
        title: t('records.confirm.deleteTitle', { name: text.period(item) }),
        message: t('attendance.assignments.removeShiftMessage', { name: text.title(item) }),
        confirmLabel: t('actions.delete'),
        destructive: true,
      },
      done: t('records.done.deleted'),
    });
  return {
    query: shiftAssignments.useList('', allowed, filters),
    empty: {
      title: t('attendance.assignments.emptyShifts'),
      message: t('attendance.assignments.emptyShiftsMessage'),
    },
    row: (item: ShiftAssignment) => ({
      title: text.title(item),
      subtitle: joinDetails([
        item.shift
          ? text.named(item.shift.name_en, item.shift.name_ar)
          : t('attendance.assignments.off'),
        item.work_mode && t(`attendance.modes.${item.work_mode}`),
        text.place(item),
      ]),
      meta: text.period(item),
      accessibilityHint: manages ? t('attendance.assignments.removeHint') : undefined,
      onPress: manages ? () => void remove(item) : undefined,
    }),
  };
}
