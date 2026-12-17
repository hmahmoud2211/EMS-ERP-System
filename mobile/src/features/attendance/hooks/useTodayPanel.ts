import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useMinute } from '@/hooks/useMinute';
import { useToday } from '@/hooks/useToday';
import { useFormatters } from '@/localization';
import { useWaitingChanges } from '@/offline';

import { CHECK_LANE, checkState } from '../utils/checkState';
import { workdayProgress } from '../utils/workday';
import { useAttendanceNowQuery } from './useAttendanceQueries';
import { useCheckText } from './useCheckText';

/** Whether the user is checked in, also while that is only on this device, and how far their day
 * is, which goes on by the minute. */
export function useTodayPanel() {
  const { t } = useTranslation();
  const format = useFormatters();
  const today = useToday();
  const query = useAttendanceNowQuery(true);
  const state = checkState(query.data, useWaitingChanges(CHECK_LANE));
  const now = useMinute(state.checkedIn !== null);
  const text = useCheckText(state, query.data?.day ?? null, today);
  const progress = workdayProgress(query.data, state, today, now);
  const share = progress && progress.minutes / progress.planned;
  return {
    query,
    text,
    /** Said of what isn't sent yet. */
    kept: state.kept ? t('attendance.check.onDevice') : null,
    progress:
      progress && share !== null
        ? {
            share,
            percent: format.number(share, { style: 'percent', maximumFractionDigits: 0 }),
            label: t('attendance.panel.progress', {
              done: format.duration(progress.minutes),
              planned: format.duration(progress.planned),
            }),
          }
        : null,
    open: () => router.push(ROUTES.attendance),
  };
}
