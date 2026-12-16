import { router, useLocalSearchParams } from 'expo-router';
import { useCallback } from 'react';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useFormatters, useTimeZone } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { readCalendarDate } from '@/utils/calendarDate';
import { addDays, wallTimeOf } from '@/utils/zonedTime';
import { withRenamedFields } from '@/validation/renameApiFields';

import { type OvertimeRead, overtimeApi } from '../api/requestsApi';
import {
  createOvertimeSchema,
  OVERTIME_API_NAMES,
  overtimeField,
  overtimeMinutes,
  type OvertimeValues,
} from '../schemas/requestSchemas';
import { toOvertimeValues } from '../utils/requestValues';
import { AFTER_REQUEST_CHANGE, overtime, useAttendanceDaysQuery } from './useAttendanceQueries';
import { useRequestTypeChoice } from './useRequestTypeChoice';

// The API takes a day this far ahead (D-104).
const DAYS_AHEAD = 31;
type Body = ReturnType<typeof toBody>;

function toBody(values: OvertimeValues) {
  return {
    // The schema has checked that there is a day.
    work_date: values.work_date ?? '',
    minutes: overtimeMinutes(values),
    reason: values.reason,
    request_type_id: values.request_type_id,
  };
}
const send = {
  create: (body: Body, headers?: Record<string, string>) =>
    withRenamedFields(overtimeApi.create(body, headers), overtimeField),
  // A returned one keeps its day and its request type.
  update: (id: string, { minutes, reason, version }: Body & { version: number }) =>
    withRenamedFields(overtimeApi.act(id, 'resubmit', { minutes, reason, version }), overtimeField),
};

/** Overtime to ask for, on a day to come or one that has passed, or to change once returned. */
export function useOvertimeFormScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { moduleOn } = usePermissions();
  const { date } = useLocalSearchParams<{ date?: string }>();
  const { date: today } = wallTimeOf(new Date(), useTimeZone());
  const { form, editing, screen } = useRecordForm({
    param: 'overtimeId',
    permissions: null,
    useRecord: overtime.useOne,
    send,
    refresh: AFTER_REQUEST_CHANGE,
    schema: createOvertimeSchema,
    empty: {
      work_date: readCalendarDate(date) || null,
      hours: '',
      minutes: '',
      reason: '',
      request_type_id: null,
    },
    toValues: useCallback((request: OvertimeRead) => toOvertimeValues(request), []),
    toBody,
    apiFields: OVERTIME_API_NAMES,
    titles: {
      create: 'attendance.overtime.new',
      update: 'attendance.overtime.edit',
      created: 'attendance.requests.sent',
      saved: 'attendance.requests.sent',
    },
    onSaved: ({ id }, created) => {
      if (!created) return goBack();
      router.replace({ pathname: ROUTES.overtimeRequest, params: { overtimeId: id } });
    },
  });
  const { control } = form;
  const allowed = moduleOn('attendance');
  const chosen = useWatch({ control, name: 'work_date' });
  const worked = chosen !== null && chosen <= today;
  const day = useAttendanceDaysQuery(null, chosen ?? '', chosen ?? '', allowed && worked).data
    ?.days[0];
  const extra = day?.attendance?.extra_minutes ?? 0;
  return {
    screen: { ...screen, allowed, saveLabel: t('attendance.requests.send') },
    control,
    /** Its day stays the same once it was sent. */
    editing,
    latest: addDays(today, DAYS_AHEAD),
    extra: extra > 0 ? t('attendance.overtime.extra', { duration: format.duration(extra) }) : null,
    types: useRequestTypeChoice('overtime', allowed && !editing),
  };
}
