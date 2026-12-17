import { useTranslation } from 'react-i18next';

import { joinDetails, useFormatters, useTimeZone } from '@/localization';
import { wallTimeOf } from '@/utils/zonedTime';

import type { AttendanceDay } from '../api/attendanceApi';
import type { CheckState } from '../utils/checkState';
import { useDayText } from './useDayText';

/** The words for where the user stands: checked in or not, since when, and what is planned for the
 * day they are checked in on, or else today. */
export function useCheckText(state: CheckState, day: AttendanceDay | null, today: string) {
  const { t } = useTranslation();
  const format = useFormatters();
  const timeZone = useTimeZone();
  const text = useDayText();
  const { checkedIn, checkedOutAt } = state;
  const when = (at: string) =>
    wallTimeOf(at, timeZone).date === today ? format.time(at) : format.dateTime(at);
  return {
    headline: t(checkedIn ? 'attendance.check.isIn' : 'attendance.check.isOut'),
    since:
      checkedIn &&
      joinDetails([
        t('attendance.check.since', { time: when(checkedIn.at) }),
        checkedIn.mode && t(`attendance.modes.${checkedIn.mode}`),
      ]),
    outAt: checkedOutAt && t('attendance.check.outAt', { time: when(checkedOutAt) }),
    plan:
      day &&
      t('attendance.check.plan', {
        day: day.date === today ? t('attendance.today') : text.date(day.date),
        plan: text.plan(day),
      }),
  };
}
