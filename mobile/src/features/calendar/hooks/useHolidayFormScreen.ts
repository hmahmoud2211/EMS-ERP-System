import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useLocalizedName } from '@/localization';

import { type HolidayCreate, holidaysApi } from '../api/workCalendarsApi';
import { createHolidaySchema, type HolidayValues } from '../schemas/workCalendarSchemas';
import { EMPTY_HOLIDAY, toHolidayBody, toHolidayValues } from '../utils/workCalendarValues';
import {
  AFTER_WORK_CALENDAR_CHANGE,
  useHolidayQuery,
  useWorkCalendarId,
} from './useWorkCalendarQueries';

const MANAGE = 'calendar.holidays.manage';

/** A new holiday of a work calendar, or one's days, with deleting it. */
export function useHolidayFormScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const calendarId = useWorkCalendarId();
  const { holidayId = '' } = useLocalSearchParams<{ holidayId?: string }>();
  const api = holidaysApi(calendarId);
  const remove = useRecordAction((id: string) => api.remove(id), AFTER_WORK_CALENDAR_CHANGE);
  const form = useRecordForm({
    param: 'holidayId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: (id, enabled) => useHolidayQuery(calendarId, id, enabled),
    send: {
      create: (body: HolidayCreate, headers?: Record<string, string>) => api.create(body, headers),
      update: api.update,
    },
    refresh: AFTER_WORK_CALENDAR_CHANGE,
    schema: createHolidaySchema,
    empty: EMPTY_HOLIDAY,
    toValues: toHolidayValues,
    toBody: toHolidayBody,
    apiFields: Object.keys(EMPTY_HOLIDAY) as (keyof HolidayValues)[],
    titles: {
      create: 'calendar.holidays.new',
      update: 'calendar.holidays.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const { record } = form;
  const askToDelete = async () => {
    const worked = await remove.run({
      send: holidayId,
      confirm: {
        title: t('records.confirm.deleteTitle', { name: name(record?.name_en, record?.name_ar) }),
        message: t('calendar.holidays.deleteMessage'),
        confirmLabel: t('actions.delete'),
        destructive: true,
      },
      done: t('records.done.deleted'),
    });
    if (worked && router.canGoBack()) router.back();
  };
  const actions: ActionItem[] = record
    ? [
        {
          key: 'delete',
          label: t('actions.delete'),
          icon: 'delete-outline',
          onPress: () => void askToDelete(),
        },
      ]
    : [];
  return { screen: { ...form.screen, actions }, control: form.form.control };
}
