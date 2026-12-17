import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRequestTypeChoice } from '@/features/approvals';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useToday } from '@/hooks/useToday';
import { useLocalizedName, useTimeZone } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { readCalendarDate } from '@/utils/calendarDate';

import { type CorrectionRead, correctionsApi, enterAttendance } from '../api/requestsApi';
import { REQUEST_KINDS } from '../constants/requestKinds';
import { firstStays, toStayValues } from '../utils/requestValues';
import { corrections, useAttendanceDaysQuery } from './useAttendanceQueries';
import type { CorrectionBody, CorrectionFormOptions } from './useCorrectionForm';
import { useDayText } from './useDayText';

const openCorrection = (saved: CorrectionRead) =>
  router.replace({ pathname: ROUTES.attendanceCorrection, params: { correctionId: saved.id } });

/**
 * One form for three things (D-104), which the route tells apart: asking for a correction of
 * one's own day (`date`), changing one that was returned (`correctionId`), and HR entering the
 * day of somebody else (`employeeId` with `date`), which counts at once.
 */
export function useCorrectionFormScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const text = useDayText();
  const timeZone = useTimeZone();
  const today = useToday();
  const { can, moduleOn } = usePermissions();
  const params = useLocalSearchParams<{
    date?: string;
    correctionId?: string;
    employeeId?: string;
  }>();
  const { correctionId = '', employeeId = null } = params;
  const entry = employeeId !== null;
  const editing = correctionId !== '';
  const allowed = entry ? can('attendance.records.manage') : moduleOn('attendance');
  const returned = corrections.useOne(correctionId, allowed && editing);
  const date = readCalendarDate(params.date);
  const days = useAttendanceDaysQuery(employeeId, date, date, allowed && !editing && date !== '');
  const { options: types } = useRequestTypeChoice(
    REQUEST_KINDS.corrections.entityType,
    allowed && !entry && !editing,
  );
  const query = editing ? returned : days;
  const day = editing ? returned.data?.day : days.data?.days[0];
  const employee = entry ? days.data?.employee : undefined;
  const title = t(
    entry
      ? 'attendance.entries.new'
      : editing
        ? 'attendance.corrections.edit'
        : 'attendance.corrections.new',
  );
  const send = (body: CorrectionBody, headers: ActionHeaders) => {
    const { request_type_id: requestType, ...asked } = body;
    if (entry) {
      return enterAttendance({ ...asked, employee_id: employeeId, work_date: date }, headers);
    }
    if (editing) {
      const version = returned.data?.version ?? 0;
      return correctionsApi.act(correctionId, 'resubmit', { ...asked, version }, headers);
    }
    return correctionsApi.create(
      { ...asked, work_date: date, request_type_id: requestType },
      headers,
    );
  };
  const form: CorrectionFormOptions | null = day
    ? {
        title,
        date: text.date(day.date),
        day,
        today,
        employee: employee ? name(employee.full_name_en, employee.full_name_ar) : null,
        initial: {
          stays: returned.data
            ? toStayValues(returned.data.stays, timeZone, name)
            : firstStays(day, timeZone, name),
          reason: returned.data?.reason ?? '',
          request_type_id: null,
        },
        types,
        send,
        sent: t(entry ? 'attendance.entries.saved' : 'approvals.records.sent'),
        onSent: editing ? () => goBack() : openCorrection,
      }
    : null;
  // Before they joined, or after they left, there is no day to correct.
  const missing = (!editing && date === '') || (query.data !== undefined && !day);
  return { title, allowed, query, missing, form };
}
