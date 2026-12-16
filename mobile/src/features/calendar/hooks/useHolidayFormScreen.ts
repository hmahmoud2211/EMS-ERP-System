import { useTranslation } from 'react-i18next';

import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useLocalizedName } from '@/localization';
import { goBack } from '@/navigation/goBack';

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
  const api = holidaysApi(calendarId);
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
  const actions = useDeleteAction({
    send: api.remove,
    refresh: AFTER_WORK_CALENDAR_CHANGE,
    record,
    name: name(record?.name_en, record?.name_ar),
    message: t('calendar.holidays.deleteMessage'),
    onDeleted: goBack,
  });
  return { screen: { ...form.screen, actions }, control: form.form.control };
}
