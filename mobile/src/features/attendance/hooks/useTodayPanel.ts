import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useToday } from '@/hooks/useToday';
import { useWaitingChanges } from '@/offline';

import { CHECK_LANE, checkState } from '../utils/checkState';
import { useAttendanceNowQuery } from './useAttendanceQueries';
import { useCheckText } from './useCheckText';
import { useWorkday } from './useWorkday';

/** Whether the user is checked in, also while that is only on this device, and how far their day
 * is. */
export function useTodayPanel() {
  const { t } = useTranslation();
  const query = useAttendanceNowQuery(true);
  const state = checkState(query.data, useWaitingChanges(CHECK_LANE));
  return {
    query,
    text: useCheckText(state, query.data?.day ?? null, useToday()),
    /** Said of what isn't sent yet. */
    kept: state.kept ? t('attendance.check.onDevice') : null,
    progress: useWorkday(query.data, state),
    open: () => router.push(ROUTES.attendance),
  };
}
