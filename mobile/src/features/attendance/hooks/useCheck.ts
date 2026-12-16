import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { apiProblemMessage, isApiError, queryClient } from '@/api';
import { useToast } from '@/components';
import { sendOrKeep } from '@/offline';

import type { AttendanceNow, WorkMode } from '../api/attendanceApi';
import { CHECK_LANE, type CheckAction, checkPath } from '../utils/checkState';
import { type PositionProblem, readPosition } from '../utils/position';
import { attendanceKeys } from './useAttendanceQueries';

export interface CheckProblem {
  /** Translated. */
  message: string;
  /** The user has to allow the location in the system's settings. */
  openSettings: boolean;
}

// The phone's clock is ahead, so what it says hasn't happened yet.
const isClockAhead = (error: unknown) =>
  isApiError(error) && error.details.some((detail) => detail.field === 'occurred_at');

/**
 * Checks in and out (D-104): at the phone's own time, with the location only if it is asked for,
 * and without a network too. What can't be sent now is kept and sent later.
 */
export function useCheck(locationCheck: AttendanceNow['location_check'] | undefined) {
  const { t } = useTranslation();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<CheckProblem | null>(null);

  const located = async (action: CheckAction) => {
    if (locationCheck === undefined || locationCheck === 'off') return {};
    const found = await readPosition();
    if (typeof found !== 'string') return { position: found };
    // Nobody is kept from checking out, and where it is only asked for, from checking in.
    return locationCheck === 'required' && action === 'in' ? found : {};
  };
  const explain = (found: PositionProblem): CheckProblem => ({
    message: t(`attendance.location.${found}`),
    openSettings: found === 'denied',
  });
  const run = async (action: CheckAction, mode?: WorkMode) => {
    setBusy(true);
    setProblem(null);
    // When they pressed, not when the phone knew where it was.
    const occurred = new Date().toISOString();
    try {
      const place = await located(action);
      if (typeof place === 'string') return setProblem(explain(place));
      const result = await sendOrKeep({
        title: `attendance.check.${action}`,
        lane: CHECK_LANE,
        method: 'POST',
        path: checkPath(action),
        body: { occurred_at: occurred, ...(mode ? { work_mode: mode } : {}), ...place },
        refreshes: [[...attendanceKeys.all]],
      });
      if (result === 'sent') {
        // The refresh that sending began: the card shows the answer before it lets go.
        const queryKey = attendanceKeys.now;
        await queryClient.invalidateQueries({ queryKey }, { cancelRefetch: false });
      }
      toast(t(`attendance.check.${result}.${action}`));
    } catch (error) {
      setProblem({
        message: isClockAhead(error)
          ? t('attendance.check.clockAhead')
          : apiProblemMessage(error, t),
        openSettings: false,
      });
    } finally {
      setBusy(false);
    }
  };
  return { busy, problem, run };
}
