import { router, useLocalSearchParams } from 'expo-router';
import { useCallback, useMemo } from 'react';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { usePeopleSource } from '@/features/employees';
import { useDepartmentSource } from '@/features/organizations';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { useLocalizedName, useTimeZone } from '@/localization';
import { usePermissions } from '@/permissions';

import { type EventRead, eventsApi } from '../api/calendarApi';
import { createEventSchema, type EventValues } from '../schemas/eventSchema';
import { audiencesOf, EMPTY_EVENT, toEventBody, toEventValues } from '../utils/eventValues';
import { events } from './useCalendarQueries';
import { REMINDERS, useReminderLabel } from './useReminderLabel';

const CREATE = 'calendar.events.create';
const MANAGE = 'calendar.events.manage';
const FIELDS = Object.keys(EMPTY_EVENT) as (keyof EventValues)[];
const TYPES = ['meeting', 'company', 'department', 'deadline'] as const;

/** A new event opens in the form's place; an edited one is under it already. */
function afterSave(event: EventRead, created: boolean) {
  if (!created && router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.calendarEvent, params: { eventId: event.id } });
}

/** Plans an event, or changes one: its organizer, or whoever manages its audience's events. */
export function useEventFormScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const timeZone = useTimeZone();
  const reminder = useReminderLabel();
  const { can, scopeOf } = usePermissions();
  const userId = useSessionSummary()?.userId;
  const { date } = useLocalSearchParams<{ date?: string }>();
  const form = useRecordForm({
    param: 'eventId',
    permissions: { create: CREATE, update: can(CREATE) ? CREATE : MANAGE },
    useRecord: events.useOne,
    send: { create: eventsApi.create, update: eventsApi.update },
    refresh: [events.keys.all],
    schema: createEventSchema,
    empty: useMemo(() => ({ ...EMPTY_EVENT, start_date: date ?? null }), [date]),
    toValues: useCallback((event: EventRead) => toEventValues(event, timeZone), [timeZone]),
    toBody: (values: EventValues) => toEventBody(values, timeZone),
    apiFields: FIELDS,
    titles: {
      create: 'calendar.new',
      update: 'calendar.edit',
      created: 'calendar.planned',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  const { record } = form;
  const { control } = form.form;
  const [visibility, allDay] = useWatch({ control, name: ['visibility', 'all_day'] });
  const own = !record || record.organizer?.id === userId;
  const audiences = new Set(audiencesOf(scopeOf(own ? CREATE : MANAGE)));
  if (record) audiences.add(record.visibility);
  const set = record?.remind_minutes_before;
  const odd = set != null && !REMINDERS.some((value) => Number(value) === set) ? [set] : [];
  return {
    screen: form.screen,
    fields: {
      control,
      allDay,
      types: TYPES.map((value) => ({ value, label: t(`calendar.types.${value}`) })),
      audiences: [...audiences].map((value) => ({
        value,
        label: t(`calendar.audiences.${value}`),
      })),
      /** Asked for, and sent, only for a department's event. */
      departments: useDepartmentSource(),
      ofDepartment: visibility === 'department',
      departmentLabel: record?.department
        ? name(record.department.name_en, record.department.name_ar)
        : null,
      reminders: [
        { value: '', label: reminder(null) },
        ...[...REMINDERS.map(Number), ...odd].map((minutes) => ({
          value: String(minutes),
          label: reminder(minutes),
        })),
      ],
      people: usePeopleSource(),
      // Inviting reads the staff directory; whoever can't read it keeps who is invited already.
      canInvite: can('employees.directory.view'),
    },
  };
}
