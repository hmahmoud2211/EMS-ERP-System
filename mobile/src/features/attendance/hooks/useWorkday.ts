import { useTranslation } from 'react-i18next';

import { useMinute } from '@/hooks/useMinute';
import { useToday } from '@/hooks/useToday';
import { useFormatters } from '@/localization';

import type { AttendanceNow } from '../api/attendanceApi';
import type { CheckState } from '../utils/checkState';
import { workdayProgress } from '../utils/workday';

export interface Workday {
  /** Of the hours planned for today, from 0 to 1 and beyond. */
  share: number;
  percent: string;
  /** Translated: "5 h 10 min of 8 h, with breaks". */
  label: string;
}

/** How much of today's plan the user has been at work for, which goes on by the minute. Null
 * before they check in, and without a plan. */
export function useWorkday(data: AttendanceNow | undefined, state: CheckState): Workday | null {
  const { t } = useTranslation();
  const format = useFormatters();
  const now = useMinute(state.checkedIn !== null);
  const progress = workdayProgress(data, state, useToday(), now);
  if (!progress) return null;
  const share = progress.minutes / progress.planned;
  return {
    share,
    percent: format.number(share, { style: 'percent', maximumFractionDigits: 0 }),
    label: t('attendance.panel.progress', {
      done: format.duration(progress.minutes),
      planned: format.duration(progress.planned),
    }),
  };
}
