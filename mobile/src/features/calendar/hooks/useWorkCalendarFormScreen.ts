import { router } from 'expo-router';
import { useCallback } from 'react';
import { useWatch } from 'react-hook-form';

import { ROUTES } from '@/config/routes';
import { useBranchSource } from '@/features/organizations';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useLocalizedName } from '@/localization';

import { type WorkCalendarRead, workCalendarsApi } from '../api/workCalendarsApi';
import { createWorkCalendarSchema, type WorkCalendarValues } from '../schemas/workCalendarSchemas';
import {
  EMPTY_WORK_CALENDAR,
  toWorkCalendarBody,
  toWorkCalendarValues,
} from '../utils/workCalendarValues';
import { AFTER_WORK_CALENDAR_CHANGE, workCalendars } from './useWorkCalendarQueries';

const MANAGE = 'calendar.work_calendars.manage';

/** A new calendar opens in the form's place, for its holidays; an edited one is under it. */
function afterSave(calendar: WorkCalendarRead, created: boolean) {
  if (!created && router.canGoBack()) router.back();
  else {
    router.replace({ pathname: ROUTES.workCalendar, params: { workCalendarId: calendar.id } });
  }
}

/** A new work calendar, or a calendar's week and branches. */
export function useWorkCalendarFormScreen() {
  const name = useLocalizedName();
  const form = useRecordForm({
    param: 'workCalendarId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: workCalendars.useOne,
    send: { create: workCalendarsApi.create, update: workCalendarsApi.update },
    refresh: AFTER_WORK_CALENDAR_CHANGE,
    schema: createWorkCalendarSchema,
    empty: EMPTY_WORK_CALENDAR,
    toValues: useCallback((item: WorkCalendarRead) => toWorkCalendarValues(item, name), [name]),
    toBody: toWorkCalendarBody,
    apiFields: ['name_en', 'name_ar', 'timezone'],
    titles: {
      create: 'calendar.workCalendars.new',
      update: 'calendar.workCalendars.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  const { control, getValues, setValue } = form.form;
  return {
    screen: form.screen,
    control,
    branches: useBranchSource(),
    days: useWatch({ control, name: 'days' }),
    /** A day just switched on starts with the hours of the one before it. */
    fillHours: (index: number) => {
      const days: WorkCalendarValues['days'] = getValues('days');
      const before = days.slice(0, index).findLast((day) => day.works && day.start && day.end);
      if (!before || days[index]?.start || days[index]?.end) return;
      setValue(`days.${index}.start`, before.start, { shouldDirty: true });
      setValue(`days.${index}.end`, before.end, { shouldDirty: true });
    },
  };
}
