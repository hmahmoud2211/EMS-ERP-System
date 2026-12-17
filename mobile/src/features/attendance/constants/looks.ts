import type { AppIconName } from '@/components';
import type { StatusTone } from '@/theme';

import type { WorkMode } from '../api/attendanceApi';

/** Where somebody works, with its icon; each has its label under `attendance.modes`. */
export const WORK_MODES: Record<WorkMode, AppIconName> = {
  office: 'office-building-outline',
  site: 'map-marker-outline',
  remote: 'home-variant-outline',
};

/**
 * What a day shows: what was recorded, or else what is known of it. Each has its label under
 * `attendance.status`.
 */
export const DAY_LOOKS = {
  open: { tone: 'info', icon: 'clock-outline' },
  present: { tone: 'success', icon: 'check-circle-outline' },
  incomplete: { tone: 'warning', icon: 'clock-alert-outline' },
  absent: { tone: 'danger', icon: 'close-circle-outline' },
  off: { tone: 'success', icon: 'check-circle-outline' },
  unrecorded: { tone: 'warning', icon: 'help-circle-outline' },
  planned: { tone: 'neutral', icon: 'calendar-clock-outline' },
  holiday: { tone: 'accent', icon: 'star-outline' },
  day_off: { tone: 'neutral', icon: 'home-variant-outline' },
  on_leave: { tone: 'accent', icon: 'beach' },
  unplanned: { tone: 'neutral', icon: 'help-circle-outline' },
} as const satisfies Record<string, { tone: StatusTone; icon: AppIconName }>;

export type DayStatus = keyof typeof DAY_LOOKS;
