import { router } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useToday } from '@/hooks/useToday';
import { useWaitingChanges } from '@/offline';

import { CHECK_LANE, checkState } from '../utils/checkState';
import { useAttendanceNowQuery } from './useAttendanceQueries';

/** Whether the user is checked in, also while that is only on this device. */
export function useAttendanceWidget() {
  const query = useAttendanceNowQuery(true);
  return {
    query,
    state: checkState(query.data, useWaitingChanges(CHECK_LANE)),
    day: query.data?.day ?? null,
    today: useToday(),
    open: () => router.push(ROUTES.attendance),
  };
}
