import { router } from 'expo-router';
import { useCallback, useMemo } from 'react';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useLocalizedName } from '@/localization';
import { goBack } from '@/navigation/goBack';

import { type ScheduleRead, schedulesApi } from '../api/setUpApi';
import { createScheduleSchema } from '../schemas/setUpSchemas';
import { EMPTY_SCHEDULE, toScheduleBody, toScheduleValues } from '../utils/scheduleValues';
import { AFTER_PLAN_CHANGE, schedules } from './useSetUpQueries';
import { MANAGE_SCHEDULES } from './useShiftScreens';

/** A new work schedule, or another week or cycle for one. */
export function useScheduleFormScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { form, screen } = useRecordForm({
    param: 'scheduleId',
    permissions: { create: MANAGE_SCHEDULES, update: MANAGE_SCHEDULES },
    useRecord: schedules.useOne,
    send: { create: schedulesApi.create, update: schedulesApi.update },
    refresh: AFTER_PLAN_CHANGE,
    schema: createScheduleSchema,
    empty: EMPTY_SCHEDULE,
    toValues: useCallback((schedule: ScheduleRead) => toScheduleValues(schedule, name), [name]),
    toBody: toScheduleBody,
    apiFields: ['code', 'name_en', 'name_ar', 'cycle_starts_on', 'timezone'],
    titles: {
      create: 'attendance.schedules.new',
      update: 'attendance.schedules.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: ({ id }, created) => {
      if (!created) return goBack();
      router.replace({ pathname: ROUTES.workSchedule, params: { scheduleId: id } });
    },
  });
  const { control } = form;
  return {
    screen,
    form,
    control,
    cyclic: useWatch({ control, name: 'kind' }) === 'cycle',
    kinds: useMemo(
      () =>
        (['weekly', 'cycle'] as const).map((value) => ({
          value,
          label: t(`attendance.schedules.kinds.${value}`),
          description: t(`attendance.schedules.kinds.${value}Helper`),
        })),
      [t],
    ),
  };
}
