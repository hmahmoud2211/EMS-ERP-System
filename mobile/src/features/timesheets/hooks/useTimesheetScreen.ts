import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useSentRecord } from '@/features/approvals';
import { useAttendedMinutes } from '@/features/attendance';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { usePermissions } from '@/permissions';

import { timesheetsApi } from '../api/timesheetsApi';
import { daysOf } from '../utils/weeks';
import { useReopenSheet } from './useReopenSheet';
import { AFTER_SHEET_CHANGE, timesheets } from './useTimesheetQueries';
import { useTimesheetText } from './useTimesheetText';

// The employee changes these in the week itself; a returned one has its own action for that.
const CORRECTED = ['draft', 'rejected'];

/** One sheet: the API shows it to whoever it is of, to whoever sees the employee's timesheets,
 * and to whoever is asked to approve it (D-109). */
export function useTimesheetScreen() {
  const { t } = useTranslation();
  const text = useTimesheetText();
  const { can, moduleOn } = usePermissions();
  const userId = useSessionSummary()?.userId;
  const { timesheetId = '' } = useLocalSearchParams<{ timesheetId: string }>();
  const allowed = moduleOn('timesheets');
  const query = timesheets.useOne(timesheetId, allowed);
  const sheet = query.data;
  const openWeek = () =>
    sheet && router.push({ pathname: ROUTES.timesheetWeek, params: { day: sheet.week_starts_on } });
  const outcome = useSentRecord({
    record: sheet,
    withdraw: ({ id, ...body }, headers) => timesheetsApi.act(id, 'withdraw', body, headers),
    refresh: AFTER_SHEET_CHANGE,
    onChange: openWeek,
  });
  // Nobody else sees a draft, and only the employee sends a sheet.
  const own = sheet?.status === 'draft' || outcome.approval?.requester?.id === userId;
  const reopening = useReopenSheet(sheet);
  const more: ActionItem[] = [];
  if (sheet && own && CORRECTED.includes(sheet.status)) {
    more.push({
      key: 'week',
      label: t('timesheets.week.open'),
      icon: 'pencil-outline',
      onPress: openWeek,
    });
  }
  if (sheet?.status === 'approved' && !own && can('timesheets.reopen')) more.push(reopening.item);
  return {
    allowed,
    query,
    sheet,
    summary: sheet && {
      employee: text.employee(sheet.employee),
      week: text.week(sheet.week_starts_on, sheet.week_ends_on),
      minutes: sheet.minutes,
      status: sheet.status,
    },
    days: sheet ? daysOf(sheet.week_starts_on, sheet.entries) : [],
    attended: useAttendedMinutes(
      sheet && own ? null : sheet?.employee.id,
      sheet?.week_starts_on ?? '',
      sheet?.week_ends_on ?? '',
    ),
    outcome: { ...outcome, more },
    reopening: reopening.reason,
  };
}
