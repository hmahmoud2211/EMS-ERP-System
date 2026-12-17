import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Linking } from 'react-native';

import type { QueryStateProps, SheetChoice } from '@/components';
import { useToday } from '@/hooks/useToday';
import { useWaitingChanges } from '@/offline';

import type { WorkMode } from '../api/attendanceApi';
import { WORK_MODES } from '../constants/looks';
import { CHECK_LANE, checkState, forgotToCheckOut } from '../utils/checkState';
import { useAttendanceNowQuery } from './useAttendanceQueries';
import { useCheck } from './useCheck';
import { useWorkday } from './useWorkday';

/** The user's own day at work, and what they can do about it now. */
export function useCheckCard() {
  const { t } = useTranslation();
  const query = useAttendanceNowQuery(true);
  const waiting = useWaitingChanges(CHECK_LANE);
  const { busy, problem, run } = useCheck(query.data?.location_check);
  const [choosing, setChoosing] = useState(false);
  const { data } = query;
  const state = checkState(data, waiting);
  const today = useToday();
  const offlineWithout = data === undefined && query.fetchStatus === 'paused';
  const planned = data?.day?.work?.work_mode;
  return {
    /** Nothing is known of the day yet; without a network, they can check in and out anyway. */
    loading: data === undefined && !offlineWithout ? (query as QueryStateProps['query']) : null,
    day: data?.day ?? null,
    today,
    state,
    progress: useWorkday(data, state),
    forgot: !state.kept && forgotToCheckOut(data, today),
    /** Their location is compared as they check in or out: said before, not only asked for. */
    locationCheck: data?.location_check ?? 'off',
    busy,
    problem,
    checkIn: () => void run('in'),
    checkOut: () => void run('out'),
    openSettings: () => void Linking.openSettings(),
    modes: {
      visible: choosing,
      open: () => setChoosing(true),
      onClose: () => setChoosing(false),
      choices: (Object.keys(WORK_MODES) as WorkMode[])
        .filter((mode) => mode !== (planned ?? 'office'))
        .map((key): SheetChoice<WorkMode> => ({
          key,
          title: t(`attendance.modes.${key}`),
          icon: WORK_MODES[key],
        })),
      onChoose: (mode: WorkMode) => {
        setChoosing(false);
        void run('in', mode);
      },
    },
  };
}
